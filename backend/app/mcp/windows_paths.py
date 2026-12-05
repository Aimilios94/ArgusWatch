"""Open Windows files and directories without following reparse points or sharing delete access."""

import os
from pathlib import Path

if os.name == "nt":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    _kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    _open = _kernel.CreateFileW
    _open.argtypes = [
        wintypes.LPCWSTR,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.LPVOID,
        wintypes.DWORD,
        wintypes.DWORD,
        wintypes.HANDLE,
    ]
    _open.restype = wintypes.HANDLE
    _name = _kernel.GetFinalPathNameByHandleW
    _name.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
    _name.restype = wintypes.DWORD
    _close = _kernel.CloseHandle
    _close.argtypes = [wintypes.HANDLE]
    _close.restype = wintypes.BOOL


def open_handle(path: Path) -> int:
    # GENERIC_READ, share read/write, OPEN_EXISTING, OPEN_REPARSE_POINT | BACKUP_SEMANTICS
    handle = _open(str(path), 0x80000000, 3, None, 3, 0x00200000 | 0x02000000, None)
    if handle == wintypes.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _close(handle)
        raise


def final_path(fd: int) -> Path:
    handle = msvcrt.get_osfhandle(fd)
    size = _name(handle, None, 0, 0)
    buffer = ctypes.create_unicode_buffer(size)
    count = _name(handle, buffer, size, 0)
    if not 0 < count < size:
        raise OSError("Cannot resolve open file.")
    value = buffer.value.removeprefix("\\\\?\\")
    if value.startswith("UNC\\"):
        value = "\\\\" + value[4:]
    return Path(value)
