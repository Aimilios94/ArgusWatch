"""Fixed Git operations over a private view of a fenced repository."""

import asyncio
import os
import re
import shutil
import stat
import subprocess
import threading
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

from fastmcp.exceptions import ToolError
from fastmcp.tools.base import ToolResult

from . import limits
from .path_fence import PathDenied, _descriptor, _relative, _verify_fd, open_fenced, resolve_path
from .results import Results, ResultTooLarge, json_result

_GIT = shutil.which("git", path=os.defpath) if os.name != "nt" else shutil.which("git")
_OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")


class _Overflow(ValueError):
    pass


def run_command(args, *, cwd, env, timeout, capture_output, text, check, shell=False):
    """Drain both pipes under one byte budget and stop Git on failure."""
    if shell or not capture_output or not 0 < timeout <= 30:
        raise ValueError
    if os.name == "nt":
        from .windows_git import capture

        returncode, outputs = capture(
            args, cwd=cwd, env=env, timeout=timeout, byte_limit=limits.MAX_GIT_OUTPUT_BYTES, overflow=_Overflow
        )
    else:
        returncode, outputs = _capture_posix(args, cwd=cwd, env=env, timeout=timeout)
    if check and returncode:
        raise ValueError("Git command refused.")
    stdout, stderr = (b.decode("utf-8") if text else bytes(b) for b in outputs)
    return subprocess.CompletedProcess(args, returncode, stdout, stderr)


def _capture_posix(args, *, cwd, env, timeout):
    with subprocess.Popen(
        args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, shell=False
    ) as child:
        outputs = [bytearray(), bytearray()]
        guard = threading.Lock()
        failed = threading.Event()
        size = 0

        def drain(pipe, output):
            nonlocal size
            try:
                while chunk := pipe.read1(65536):
                    with guard:
                        size += len(chunk)
                        if size > limits.MAX_GIT_OUTPUT_BYTES:
                            failed.set()
                            child.kill()
                            return
                        output.extend(chunk)
            except OSError:
                failed.set()
                child.kill()

        threads = [
            threading.Thread(target=drain, args=pair)
            for pair in zip((child.stdout, child.stderr), outputs, strict=True)
        ]
        for thread in threads:
            thread.start()
        try:
            child.wait(timeout=timeout)
        finally:
            if child.poll() is None:
                child.kill()
                child.wait()
            for thread in threads:
                thread.join()
        if failed.is_set():
            raise _Overflow
        return child.returncode, outputs


def _environment():
    env = {
        "LC_ALL": "C",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_ALLOW_PROTOCOL": "",
        "GIT_TERMINAL_PROMPT": "0",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_PAGER": "",
        "GIT_LFS_SKIP_SMUDGE": "1",
    }
    if os.name == "nt":
        env["SystemRoot"] = os.environ["SystemRoot"]
    return env


def _anchor(path, fd):
    # The parent process retains this handle for the entire operation. Its
    # procfs alias still identifies the same directory if a caller renames it.
    return path if os.name == "nt" else Path(f"/proc/{os.getpid()}/fd/{fd}")


class RepositoryTooLarge(ToolError):
    def reply(self) -> ToolResult:
        return ToolResult(content="Repository too large.", is_error=True)


class CallDeadlineExceeded(Exception):
    """The wall-clock deadline for the entire call expired."""


def _remaining(deadline):
    seconds = deadline - time.monotonic()
    if seconds <= 0:
        raise CallDeadlineExceeded("Call deadline exceeded.")
    return seconds


def _remove_windows_tree(path, deadline):
    # The directory handle denies renames while child paths are in use.
    with _descriptor(path, directory=True):
        for child in path.iterdir():
            _remaining(deadline)
            info = child.lstat()
            if info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
                if info.st_file_attributes & stat.FILE_ATTRIBUTE_DIRECTORY:
                    child.rmdir()
                else:
                    child.unlink()
            elif stat.S_ISDIR(info.st_mode):
                _remove_windows_tree(child, deadline)
            else:
                child.unlink()
    path.rmdir()


def _remove_stale(meta, deadline):
    cutoff = time.time() - 600
    for path in meta.glob("mcp-*"):
        _remaining(deadline)
        try:
            info = path.lstat()
            if (
                not stat.S_ISDIR(info.st_mode)
                or info.st_mtime >= cutoff
                or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            ):
                continue
            if os.name == "nt":
                _remove_windows_tree(path, deadline)
            else:
                # Remove the stale directory by path after the lstat checks above.
                shutil.rmtree(path)
        except (OSError, PathDenied, RecursionError):
            continue


def _names(root, relative):
    with open_fenced(root, relative, directory=True) as fd:
        return os.listdir(_anchor(root / relative, fd))


def _ordinary_metadata(meta):
    top = set(_names(meta, "."))
    if (
        not {"HEAD", "objects", "refs", "config"} <= top
        or top.intersection({"commondir", "gitdir", "worktrees", "config.worktree", "reftable", "shallow"})
        or any(name.startswith("sharedindex.") for name in top)
    ):
        raise PathDenied()
    if "info" in _names(meta, "objects") and {"alternates", "http-alternates"} & set(_names(meta, "objects/info")):
        raise PathDenied()
    return top


def _metadata_files(meta):
    yield "HEAD"
    for optional in ("index", "packed-refs", "info/exclude", "info/attributes"):
        if (meta / optional).exists():
            yield optional
    pending = ["refs"]
    while pending:
        parent = pending.pop()
        for name in _names(meta, parent):
            raw = f"{parent}/{name}"
            if name.endswith(".lock"):
                continue
            if resolve_path(meta, raw).is_dir():
                pending.append(raw)
            else:
                yield raw
    for name in _names(meta, "objects"):
        if name == "pack":
            for entry in _names(meta, "objects/pack"):
                if re.fullmatch(r"pack-[a-f0-9]{40,64}\.(?:idx|pack)", entry):
                    yield f"objects/pack/{entry}"
        elif re.fullmatch("[0-9a-f]{2}", name):
            for entry in _names(meta, f"objects/{name}"):
                if _OID.fullmatch(name + entry):
                    yield f"objects/{name}/{entry}"


class _View:
    def __init__(self, path, meta, scratch, deadline):
        self.deadline = deadline
        self.remaining_bytes = limits.MAX_GIT_SNAPSHOT_BYTES
        self.repo = path
        self.meta = meta
        self.work = scratch
        self.git = scratch / ".git"
        self.env = _environment()

    def copy_stream(self, source, target, max_bytes=None):
        copied = 0
        while True:
            _remaining(self.deadline)
            chunk = source.read(64 * 1024)
            if not chunk:
                return copied
            copied += len(chunk)
            if max_bytes is not None and copied > max_bytes:
                raise RepositoryTooLarge
            target.write(chunk)

    def copy_file(self, root, relative, dest, *, placeholder=False):
        _remaining(self.deadline)
        with open_fenced(root, relative) as fd:
            if not placeholder and os.fstat(fd).st_size > self.remaining_bytes:
                raise RepositoryTooLarge
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("wb") as target, os.fdopen(fd, "rb", closefd=False) as source:
                if not placeholder:
                    self.remaining_bytes -= self.copy_stream(source, target, max_bytes=self.remaining_bytes)
            if os.name != "nt":
                dest.chmod(0o755 if os.fstat(fd).st_mode & stat.S_IXUSR else 0o644)

    def command(self, *args, pathspec_magic=False):
        if not _GIT:
            raise ValueError
        command = [
            _GIT,
            "--no-pager",
            *([] if pathspec_magic else ["--literal-pathspecs"]),
            "--git-dir=.git",
            "--work-tree=.",
            "-c",
            "core.hooksPath=" + os.devnull,
            "-c",
            "core.fsmonitor=false",
            "-c",
            "credential.helper=",
            "-c",
            "gc.auto=0",
            "-c",
            "maintenance.auto=false",
            "-c",
            "user.name=ArgusWatch",
            "-c",
            "user.email=arguswatch@localhost",
            *args,
        ]
        try:
            result = run_command(
                command,
                cwd=self.work,
                env=self.env,
                timeout=min(30, _remaining(self.deadline)),
                capture_output=True,
                text=True,
                check=True,
            )
        except _Overflow:
            raise ResultTooLarge from None
        return result.stdout

    def snapshot(self):
        _remaining(self.deadline)
        with open_fenced(self.meta, "config") as fd:
            total = os.fstat(fd).st_size
        files = []
        if total > self.remaining_bytes:
            raise RepositoryTooLarge
        for relative in _metadata_files(self.meta):
            _remaining(self.deadline)
            with open_fenced(self.meta, relative) as fd:
                total += os.fstat(fd).st_size
            if total > self.remaining_bytes:
                raise RepositoryTooLarge
            files.append(relative)

        (self.git / "objects").mkdir(parents=True)
        (self.git / "refs/heads").mkdir(parents=True)
        # Inspect only format settings, using Git's config parser outside the
        # source repo, with includes off. Never install the source configuration.
        source = self.git / "source-config"
        self.copy_file(self.meta, "config", source)
        settings = self.command("config", "--no-includes", "--file", ".git/source-config", "--null", "--list")
        source.unlink()
        for item in settings.split("\0"):
            key, _, value = item.partition("\n")
            if key == "extensions.objectformat" and value in {"sha1", "sha256"}:
                self.command("config", "--file", ".git/config", "core.repositoryformatversion", "1")
                self.command("config", "--file", ".git/config", key, value)
            elif key in {"core.filemode", "core.ignorecase"} and value.lower() in {"true", "false"}:
                self.command("config", "--file", ".git/config", key, value.lower())
            elif key.startswith("extensions.") or (key == "core.repositoryformatversion" and value not in {"0", "1"}):
                raise PathDenied()
        for relative in files:
            self.copy_file(self.meta, relative, self.git / relative)

    def visible(self, raw):
        try:
            relative = _relative(self.repo, raw)
            if relative.as_posix() != raw or relative.name.casefold() == ".env.example":
                return False
            # A deleted path can have a missing parent. Check every existing
            # ancestor without following any link, including a dangling one.
            for parent in (*reversed(relative.parents), relative):
                if os.path.lexists(self.repo / parent):
                    resolve_path(self.repo, parent.as_posix())
            return True
        except (OSError, PathDenied):
            return False

    def copy_controls(self, paths, names):
        parents = {parent for raw in paths for parent in Path(raw).parents}
        controls = {(parent / name).as_posix() for parent in parents for name in names}
        for raw in sorted(controls - paths):
            if os.path.lexists(self.repo / raw):
                self.copy_file(self.repo, raw, self.work / raw)

    def working_files(self, *, status):
        tracked = set(self.command("ls-files", "-z").split("\0"))
        if status:
            pending = ["."]
            while pending:
                parent = pending.pop()
                for name in _names(self.repo, parent):
                    raw = (Path(parent) / name).as_posix()
                    if not self.visible(raw):
                        continue
                    if (self.repo / raw).is_dir():
                        if not (self.repo / raw / ".git").exists():
                            pending.append(raw)
                    else:
                        self.copy_file(
                            self.repo,
                            raw,
                            self.work / raw,
                            placeholder=raw not in tracked and name not in {".gitignore", ".gitattributes"},
                        )
        else:
            files = {raw for raw in tracked if raw and self.visible(raw) and (self.repo / raw).is_file()}
            for raw in files:
                self.copy_file(self.repo, raw, self.work / raw)
            self.copy_controls(files, (".gitattributes",))

    def status(self):
        self.working_files(status=True)
        records = (
            self.command(
                "status", "--porcelain=v1", "--branch", "-z", "--no-renames", "--ignore-submodules=all", "-uall"
            )
            .rstrip("\0")
            .split("\0")
        )
        branch = records[0]
        changes = [r for r in records[1:] if self.visible(r[3:])]
        return {"change_count": len(changes), "quoted_data": {"branch": branch.removeprefix("## ")}}, "\n".join(
            [branch, *changes]
        )

    def diff(self, staged):
        if not staged:
            self.working_files(status=False)
        command = ["diff", "--no-ext-diff", "--no-textconv", "--no-renames", "--ignore-submodules=all"]
        if staged:
            command.append("--cached")
        names = self.command(*command, "--name-only", "-z").split("\0")[:-1]
        # A Git pathspec also matches descendants. Exclude forbidden changes
        # explicitly, including during staged file-to-directory transitions.
        exclusions = [f":(top,exclude,literal){raw}" for raw in names if not self.visible(raw)]
        count = len(names) - len(exclusions)
        patch = self.command(*command, "--", *exclusions, pathspec_magic=True) if count else ""
        return {"change_count": count}, patch

    def log(self, limit):
        records = self.command("log", f"-{limit}", "--format=%H %s", "-z", "--").rstrip("\0")
        return {"commit_count": records.count("\0") + bool(records)}, records.replace("\0", "\n")

    def commit(self, message, paths):
        if not paths or not message.strip():
            raise ValueError
        selected = set()
        existing = set()
        for raw in paths:
            path = resolve_path(self.repo, raw, write=True)
            relative = path.relative_to(self.repo).as_posix()
            if not self.visible(relative) or path.is_dir():
                raise PathDenied()
            if path.exists():
                self.copy_file(self.repo, relative, self.work / relative)
                existing.add(relative)
            selected.add(relative)
        self.copy_controls(selected, (".gitignore", ".gitattributes"))
        paths = sorted(selected)
        indexed = self.command("ls-files", "-z", "--", *paths).split("\0")[:-1]
        if not selected.issuperset(indexed):
            raise PathDenied()
        # Adding a nested file would implicitly remove any staged file at an
        # ancestor, even when that staged file is absent from HEAD.
        parents = sorted({p.as_posix() for raw in selected for p in Path(raw).parents if p != Path(".")})
        if parents:
            entries = self.command("ls-files", "-z", "--", *parents).split("\0")[:-1]
            if not set(parents).isdisjoint(entries):
                raise PathDenied()
        to_stage = existing.union(indexed)
        if to_stage:
            self.command("add", "-A", "--", *sorted(to_stage))
        self.command("commit", "--only", "--no-gpg-sign", "-m", message, "--", *paths)
        oid = self.command("rev-parse", "--verify", "HEAD").strip()
        if not _OID.fullmatch(oid):
            raise ValueError
        changed = self.command(
            "diff-tree", "--root", "--no-commit-id", "--no-renames", "--name-only", "-r", "-z", oid, "--"
        )
        if not selected.issuperset(changed.split("\0")[:-1]):
            raise PathDenied()
        return oid


class _GitLock:
    def __init__(self, path, destination, parent_fd, parent):
        self.path = path
        self.destination = destination
        self.stream = path.open("xb")
        self.identity = os.fstat(self.stream.fileno())
        self.published = False
        self.parent_fd = parent_fd
        self.parent = parent

    def publish(self):
        self.stream.close()
        _verify_fd(self.parent_fd, self.parent, directory=True)
        if not os.path.samestat(self.identity, self.path.lstat()):
            raise PathDenied()
        os.replace(self.path, self.destination)
        self.published = True

    def close(self):
        self.stream.close()
        if not self.published:
            try:
                if os.path.samestat(self.identity, self.path.lstat()):
                    self.path.unlink()
            except FileNotFoundError:
                pass


@contextmanager
def _locked_file(meta, relative, *, create_parents=False):
    """Acquire a standard Git lock in a pinned directory, for atomic replacement."""
    path = meta / _relative(meta, relative)
    parent = meta
    with ExitStack() as stack:
        fd = stack.enter_context(_descriptor(parent, directory=True))
        for part in path.parent.relative_to(meta).parts:
            anchor = _anchor(parent, fd)
            parent /= part
            if create_parents:
                (anchor / part).mkdir(exist_ok=True)
            fd = stack.enter_context(_descriptor(parent, directory=True, parent=fd))
        dest = _anchor(parent, fd) / path.name
        lock = _GitLock(dest.with_name(path.name + ".lock"), dest, fd, parent)
        stack.callback(lock.close)
        yield lock


def _ref_name(meta):
    with open_fenced(meta, "HEAD") as fd, os.fdopen(fd, "rb", closefd=False) as stream:
        head = stream.read(1025).decode("utf-8").rstrip("\n")
    if _OID.fullmatch(head):
        return "HEAD"
    if len(head) > 1024 or not head.startswith("ref: refs/heads/"):
        raise PathDenied()
    name = head.removeprefix("ref: ")
    if _relative(meta, name).as_posix() != name:
        raise PathDenied()
    return name


class GitTools:
    def __init__(self, root: Path, results: Results):
        self.root = root
        self.results = results

    def _invoke(self, repo, operation, *args):
        deadline = time.monotonic() + limits.GIT_CALL_SECONDS
        path = resolve_path(self.root, repo)
        meta = path / ".git"
        with (
            open_fenced(self.root, repo, directory=True) as repo_fd,
            _descriptor(meta, directory=True, parent=repo_fd) as meta_fd,
            ExitStack() as locks,
        ):
            _remove_stale(_anchor(meta, meta_fd), deadline)
            top = _ordinary_metadata(meta)
            writing = operation in {"branch", "commit"}
            if writing:
                # Take native locks before snapshotting HEAD, refs and the index.
                # Other Git writers either finish first or see a locked repository.
                head_lock = locks.enter_context(_locked_file(meta, "HEAD"))
                locks.enter_context(_locked_file(meta, "packed-refs"))
                ref = _ref_name(meta)
                if operation == "branch":
                    (name,) = args
                    if not name or name.startswith("-") or name in {"@", "HEAD"}:
                        raise ValueError
                    ref = f"refs/heads/{name}"
                    if _relative(meta, ref).as_posix() != ref or any(
                        part.endswith(".lock") for part in Path(ref).parts
                    ):
                        raise PathDenied()
                else:
                    if {"MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply"} & top:
                        raise PathDenied()
                    index_lock = locks.enter_context(_locked_file(meta, "index"))

            with TemporaryDirectory(dir=_anchor(meta, meta_fd), prefix="mcp-") as tmp:
                view = _View(path, meta, Path(tmp), deadline)
                if writing:
                    # Validate the ref with Git before allowing it to create any
                    # directories in the destination. HEAD is valid when detached.
                    if ref != "HEAD":
                        view.command("check-ref-format", ref)
                        ref_lock = locks.enter_context(_locked_file(meta, ref, create_parents=True))
                    else:
                        ref_lock = head_lock
                view.snapshot()
                if operation == "branch":
                    view.command("branch", "--no-track", "--", name, "HEAD")
                    result = {"created": True, "quoted_data": {"ref": ref}}
                elif operation == "commit":
                    # Preserve the source object set. Only newly written loose
                    # objects must be installed before the new ref becomes visible.
                    quarantine = view.git / "new-objects"
                    quarantine.mkdir()
                    view.env.update(
                        GIT_OBJECT_DIRECTORY=".git/new-objects",
                        GIT_ALTERNATE_OBJECT_DIRECTORIES=".git/objects",
                    )
                    result = {"object_id": view.commit(*args)}
                else:
                    handler = {"status": view.status, "diff": view.diff, "log": view.log}[operation]
                    result = handler(*args)
                _remaining(deadline)
                _verify_fd(repo_fd, path, directory=True)
                _verify_fd(meta_fd, meta, directory=True)
                if writing:
                    oid = (view.git / ref).read_text("ascii").strip()
                    if not _OID.fullmatch(oid):
                        raise PathDenied()
                    ref_lock.stream.write((oid + "\n").encode("ascii"))
                    if operation == "commit":
                        for loose in quarantine.glob("*/*"):
                            _remaining(deadline)
                            if not _OID.fullmatch(loose.parent.name + loose.name):
                                raise PathDenied()
                            relative = "objects/" + loose.parent.name + "/" + loose.name
                            with _locked_file(meta, relative, create_parents=True) as lock:
                                if not lock.destination.exists():
                                    with loose.open("rb") as source:
                                        view.remaining_bytes -= view.copy_stream(
                                            source, lock.stream, max_bytes=view.remaining_bytes
                                        )
                                    lock.publish()
                        with (view.git / "index").open("rb") as source:
                            view.remaining_bytes -= view.copy_stream(
                                source, index_lock.stream, max_bytes=view.remaining_bytes
                            )
                        index_lock.stream.flush()
                    _remaining(deadline)
                    ref_lock.publish()
                    if operation == "commit":
                        index_lock.publish()
                return result

    async def _read(self, repo, operation, *args):
        fields, text = await asyncio.to_thread(self._invoke, repo, operation, *args)
        return json_result(result_id=self.results.save(text), **fields)

    async def git_status(self, repo: str) -> ToolResult:
        """Return the branch, change count and a pointer to quoted repository status."""
        return await self._read(repo, "status")

    async def git_diff(self, repo: str, staged: bool = False) -> ToolResult:
        """Return the changed file count and a pointer to the fenced diff."""
        return await self._read(repo, "diff", staged)

    async def git_log(self, repo: str, limit: int = 10) -> ToolResult:
        """Return a commit count and a pointer to recent commit IDs and subjects."""
        if not limits.MIN_GIT_LOG_LIMIT <= limit <= limits.MAX_GIT_LOG_LIMIT:
            raise ValueError
        return await self._read(repo, "log", limit)

    async def git_branch(self, repo: str, name: str) -> ToolResult:
        """Create a branch at HEAD and return its quoted ref name."""
        return json_result(**await asyncio.to_thread(self._invoke, repo, "branch", name))

    async def git_commit(self, repo: str, message: str, paths: list[str]) -> ToolResult:
        """Commit exactly the listed fenced files and return the new object ID."""
        if len(message) > limits.MAX_COMMIT_MESSAGE_CHARS or len(paths) > limits.MAX_COMMIT_PATHS:
            raise ToolError("Tool call refused.")
        return json_result(**await asyncio.to_thread(self._invoke, repo, "commit", message, paths))
