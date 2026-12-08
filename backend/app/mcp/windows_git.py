"""Contain Git's Windows process tree and read pipes without blocking readers."""

import os
import subprocess
import time
from contextlib import contextmanager, suppress

if os.name == "nt":
    import _winapi
    import ctypes
    import msvcrt
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _dword = wintypes.DWORD
    _handle = wintypes.HANDLE
    _pointer = wintypes.LPVOID
    _bool = wintypes.BOOL

    def _api(name, result, *args):
        function = getattr(_kernel, name)
        function.restype = result
        function.argtypes = args
        return function

    class _ThreadEntry(ctypes.Structure):
        _fields_ = [
            ("size", _dword),
            ("usage", _dword),
            ("thread_id", _dword),
            ("process_id", _dword),
            ("base_priority", wintypes.LONG),
            ("delta_priority", wintypes.LONG),
            ("flags", _dword),
        ]

    class _JobLimits(ctypes.Structure):
        # JOBOBJECT_BASIC_LIMIT_INFORMATION
        _fields_ = [
            ("process_time", ctypes.c_longlong),
            ("job_time", ctypes.c_longlong),
            ("flags", _dword),
            ("min_working_set", ctypes.c_size_t),
            ("max_working_set", ctypes.c_size_t),
            ("active_process_limit", _dword),
            ("affinity", ctypes.c_size_t),
            ("priority", _dword),
            ("scheduling", _dword),
        ]

    class _ExtendedJobLimits(ctypes.Structure):
        _fields_ = [
            ("basic", _JobLimits),
            ("io_counters", ctypes.c_ulonglong * 6),
            ("memory_limits_and_peaks", ctypes.c_size_t * 4),
        ]

    class _JobAccounting(ctypes.Structure):
        _fields_ = [
            ("times", ctypes.c_longlong * 4),
            ("page_faults", _dword),
            ("processes", _dword),
            ("active", _dword),
            ("terminated", _dword),
        ]

    _create_job = _api("CreateJobObjectW", _handle, _pointer, wintypes.LPCWSTR)
    _set_job = _api("SetInformationJobObject", _bool, _handle, ctypes.c_int, _pointer, _dword)
    _assign = _api("AssignProcessToJobObject", _bool, _handle, _handle)
    _terminate = _api("TerminateJobObject", _bool, _handle, wintypes.UINT)
    _query_job = _api("QueryInformationJobObject", _bool, _handle, ctypes.c_int, _pointer, _dword, _pointer)
    _snapshot = _api("CreateToolhelp32Snapshot", _handle, _dword, _dword)
    _first = _api("Thread32First", _bool, _handle, ctypes.POINTER(_ThreadEntry))
    _next = _api("Thread32Next", _bool, _handle, ctypes.POINTER(_ThreadEntry))
    _open_thread = _api("OpenThread", _handle, _dword, _bool, _dword)
    _resume = _api("ResumeThread", _dword, _handle)

_CREATE_SUSPENDED = 0x00000004
_KILL_ON_JOB_CLOSE = 0x00002000
_POLL_SECONDS = 0.001
_CLEANUP_SECONDS = 1


def _checked(result):
    if not result:
        raise ctypes.WinError(ctypes.get_last_error())
    return result


@contextmanager
def _job():
    job = _checked(_create_job(None, None))
    try:
        limits = _ExtendedJobLimits()
        limits.basic.flags = _KILL_ON_JOB_CLOSE
        _checked(_set_job(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)))
        yield job
    finally:
        _winapi.CloseHandle(job)


def _resume_child(pid):
    # Popen closes the primary thread handle, so find that thread by the PID
    # while the process is still suspended and has not run any code.
    snapshot = _snapshot(0x00000004, 0)  # TH32CS_SNAPTHREAD
    if snapshot == _handle(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        entry = _ThreadEntry()
        entry.size = ctypes.sizeof(entry)
        more = _first(snapshot, ctypes.byref(entry))
        while more:
            if entry.process_id == pid:
                thread = _checked(_open_thread(0x0002, False, entry.thread_id))  # THREAD_SUSPEND_RESUME
                try:
                    if _resume(thread) == 0xFFFFFFFF:
                        raise ctypes.WinError(ctypes.get_last_error())
                    return
                finally:
                    _winapi.CloseHandle(thread)
            entry.size = ctypes.sizeof(entry)
            more = _next(snapshot, ctypes.byref(entry))
        raise OSError("Git startup thread unavailable.")
    finally:
        _winapi.CloseHandle(snapshot)


def _pipe_chunk(fd, max_bytes):
    try:
        available = _winapi.PeekNamedPipe(msvcrt.get_osfhandle(fd))[0]
    except OSError as error:
        if error.winerror in {109, 232, 233}:  # The last writer closed the pipe.
            return None
        raise
    # There is no other reader, so this read cannot wait for additional bytes.
    return os.read(fd, min(available, max_bytes, 65536)) if available else b""


def _capture(child, deadline, timeout, byte_limit, overflow):
    buffers = [bytearray(), bytearray()]
    pipes = {child.stdout.fileno(): buffers[0], child.stderr.fileno(): buffers[1]}
    remaining_bytes = byte_limit
    while pipes:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise subprocess.TimeoutExpired(child.args, timeout)
        progress = False
        for fd, output in list(pipes.items()):
            chunk = _pipe_chunk(fd, remaining_bytes + 1)
            if chunk is None:
                del pipes[fd]
            elif chunk:
                remaining_bytes -= len(chunk)
                if remaining_bytes < 0:
                    raise overflow
                output.extend(chunk)
                progress = True
        if pipes and not progress:
            time.sleep(min(_POLL_SECONDS, remaining))
    child.wait(timeout=max(0, deadline - time.monotonic()))
    return buffers


def _stop_job(job, child):
    # Wait briefly for the tree to release scratch files before the caller
    # removes the snapshot. Kill-on-close still applies if the wait expires.
    _checked(_terminate(job, 1))
    deadline = time.monotonic() + _CLEANUP_SECONDS
    accounting = _JobAccounting()
    while time.monotonic() < deadline:
        _checked(_query_job(job, 1, ctypes.byref(accounting), ctypes.sizeof(accounting), None))
        if not accounting.active:
            break
        time.sleep(_POLL_SECONDS)
    with suppress(subprocess.TimeoutExpired):
        child.wait(timeout=max(0, deadline - time.monotonic()))


def capture(args, *, cwd, env, timeout, byte_limit, overflow):
    deadline = time.monotonic() + timeout
    with _job() as job:
        child = subprocess.Popen(
            args,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            creationflags=_CREATE_SUSPENDED,
        )
        assigned = False
        try:
            # Associate before resuming so even the Git for Windows launcher
            # cannot start a child outside the job.
            _checked(_assign(job, child._handle))
            assigned = True
            _resume_child(child.pid)
            outputs = _capture(child, deadline, timeout, byte_limit, overflow)
            return child.returncode, outputs
        finally:
            try:
                if assigned:
                    _stop_job(job, child)
                else:
                    child.kill()
                    with suppress(subprocess.TimeoutExpired):
                        child.wait(timeout=_CLEANUP_SECONDS)
            finally:
                child.stdout.close()
                child.stderr.close()
