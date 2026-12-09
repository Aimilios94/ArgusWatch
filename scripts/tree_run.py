"""Run a command with a deadline and kill its whole process tree on expiry.

`subprocess.run(timeout=...)` kills only the direct child. A stuck pytest or Git child
keeps the pipes open and the caller waits forever, so the gate and the host checks
use this instead for every long step.
"""

import os
import signal
import subprocess

KILL_TIMEOUT_S = 5


def kill_tree(proc):
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                check=True,
                timeout=KILL_TIMEOUT_S,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except (OSError, subprocess.SubprocessError):
            try:
                proc.kill()
            except OSError:
                pass  # The root already exited.
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def run(command, *, timeout=None, check=False, input=None, capture_output=False, **kwargs):
    """Same result as subprocess.run; on a timeout the tree is killed, then TimeoutExpired is raised."""
    if timeout is None:
        return subprocess.run(command, check=check, input=input, capture_output=capture_output, **kwargs)
    if capture_output:
        kwargs.setdefault("stdout", subprocess.PIPE)
        kwargs.setdefault("stderr", subprocess.PIPE)
    if input is not None:
        kwargs["stdin"] = subprocess.PIPE
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    # Popen's context manager would wait without a deadline on exit, so it is not used.
    proc = subprocess.Popen(command, **group, **kwargs)
    try:
        stdout, stderr = proc.communicate(input, timeout=timeout)
    except subprocess.TimeoutExpired as expired:
        kill_tree(proc)
        try:
            stdout, stderr = proc.communicate(timeout=KILL_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            stdout, stderr = expired.output, expired.stderr
            if os.name != "nt":
                for stream in (proc.stdout, proc.stderr):
                    if stream:
                        stream.close()
            proc.poll()
        raise subprocess.TimeoutExpired(command, timeout, output=stdout, stderr=stderr) from None
    except BaseException:
        kill_tree(proc)
        raise
    if check and proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, command, stdout, stderr)
    return subprocess.CompletedProcess(command, proc.returncode, stdout, stderr)
