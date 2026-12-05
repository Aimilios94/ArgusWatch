"""Validate project paths and bind file operations to checked directories."""

import os
import re
import stat
import sys
from contextlib import ExitStack, contextmanager
from pathlib import Path, PureWindowsPath
from secrets import token_hex

from .limits import MAX_WRITE_BYTES


class PathDenied(ValueError):
    def __init__(self):
        super().__init__("Project path unavailable.")


_PROTECTED = {".git", ".claude", ".vibe", ".codex"}
_ENV_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=")
_DIR_FLAGS = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
_HAS_OPENAT = sys.platform == "linux" and os.open in os.supports_dir_fd and hasattr(os, "O_NOFOLLOW")


def _before_open(root: Path, raw: str, *, write: bool):
    """Synchronization point between input validation and descriptor traversal."""


def _before_final_io(parent_fd: int, *, write: bool):
    """Synchronization point before the final descriptor check and leaf operation."""


def _relative(root: Path, raw: str) -> Path:
    if not isinstance(raw, str) or not raw or "\0" in raw or "\\" in raw or raw.startswith(("//", "~")):
        raise PathDenied()
    if PureWindowsPath(raw).drive:
        raise PathDenied()
    path = Path(raw)
    if path.is_absolute():
        if not path.is_relative_to(root):
            raise PathDenied()
        path = path.relative_to(root)
    previous = ""
    for part in path.parts:
        name = part.casefold()
        if name == ".." or name in _PROTECTED or (previous, name) == ("checks", "locked"):
            raise PathDenied()
        if name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            raise PathDenied()
        if os.name == "nt" and (part.endswith((" ", ".")) or ":" in part or PureWindowsPath(part).is_reserved()):
            raise PathDenied()
        previous = name
    return path


def _check_type(info: os.stat_result, *, directory: bool):
    if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise PathDenied()
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise PathDenied()
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise PathDenied()


def resolve_path(root: Path, raw: str, *, write: bool = False) -> Path:
    relative = _relative(root, raw)
    path = root
    try:
        for index, part in enumerate(relative.parts, 1):
            path = path / part
            last = index == len(relative.parts)
            try:
                info = path.lstat()
            except FileNotFoundError:
                if last and write:
                    break
                raise
            _check_type(info, directory=not last or stat.S_ISDIR(info.st_mode))
    except OSError:
        raise PathDenied() from None
    return path


def _verify_fd(fd: int, path: Path, *, directory: bool):
    _check_type(os.fstat(fd), directory=directory)
    if os.name == "nt":
        from .windows_paths import final_path

        actual = final_path(fd)
    else:
        actual = Path(os.readlink(f"/proc/self/fd/{fd}"))
    if actual != path:
        raise PathDenied()


@contextmanager
def _descriptor(path: Path, *, directory: bool, parent: int | None = None):
    if _HAS_OPENAT:
        flags = _DIR_FLAGS if directory else os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        fd = os.open(path.name if parent is not None else path, flags, dir_fd=parent)
    elif os.name == "nt":
        from .windows_paths import open_handle

        fd = open_handle(path)
    else:
        raise PathDenied()
    try:
        _verify_fd(fd, path, directory=directory)
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _parent(root: Path, path: Path):
    with ExitStack() as stack:
        current = root
        fd = stack.enter_context(_descriptor(root, directory=True))
        for part in path.relative_to(root).parts:
            current /= part
            fd = stack.enter_context(_descriptor(current, directory=True, parent=fd))
        yield fd


@contextmanager
def open_fenced(root: Path, raw: str, *, directory: bool = False):
    path = resolve_path(root, raw)
    _before_open(root, raw, write=False)
    try:
        parent_path = root if path == root else path.parent
        with _parent(root, parent_path) as parent:
            _before_final_io(parent, write=False)
            _verify_fd(parent, parent_path, directory=True)
            if path == root:
                if not directory:
                    raise PathDenied()
                yield parent
            else:
                with _descriptor(path, directory=directory, parent=parent) as fd:
                    yield fd
    except OSError:
        raise PathDenied() from None


def env_names(text: str) -> str:
    """Expose assignment names only, dropping comments and unrecognized lines."""
    return "".join(match[0] + "\n" for line in text.splitlines() if (match := _ENV_NAME.match(line)))


def write_fenced(root: Path, raw: str, text: str) -> None:
    path = resolve_path(root, raw, write=True)
    data = text.encode("utf-8")
    if len(data) > MAX_WRITE_BYTES or path == root:
        raise PathDenied()
    if path.name.casefold() == ".env.example" and any(
        line and not _ENV_NAME.fullmatch(line) for line in text.split("\n")
    ):
        raise PathDenied()
    _before_open(root, raw, write=True)
    try:
        with _parent(root, path.parent) as parent:
            # On Windows the checked directory handles deny rename and deletion.
            relative = {} if os.name == "nt" else {"dir_fd": parent}
            temp = path.parent / (".mcp-" + token_hex(16))
            source = temp if os.name == "nt" else temp.name
            dest = path if os.name == "nt" else path.name
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
            fd = os.open(source, flags, 0o600, **relative)
            try:
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                    temp_info = os.fstat(stream.fileno())
                _before_final_io(parent, write=True)
                _verify_fd(parent, path.parent, directory=True)
                if not os.path.samestat(temp_info, os.stat(source, follow_symlinks=False, **relative)):
                    raise PathDenied()
                try:
                    dest_info = os.stat(dest, follow_symlinks=False, **relative)
                except FileNotFoundError:
                    pass
                else:
                    _check_type(dest_info, directory=False)
                    if os.name == "nt":
                        with _descriptor(path, directory=False):
                            pass
                if os.name == "nt":
                    os.replace(source, dest)
                else:
                    os.replace(source, dest, src_dir_fd=parent, dst_dir_fd=parent)
            finally:
                try:
                    os.unlink(source, **relative)
                except FileNotFoundError:
                    pass
    except OSError:
        raise PathDenied() from None
