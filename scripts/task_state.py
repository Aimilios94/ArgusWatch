"""Trusted launcher records and validation of the one file returned by a task."""

import json
import os
import re
import stat
from contextlib import ExitStack, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

if __package__:
    from . import session_checks, session_host
else:
    import session_checks
    import session_host

TASK = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}", re.ASCII)
TOKEN = re.compile(r"[0-9a-f]{32}", re.ASCII)
SUMMARY_LIMIT = 64 * 1024
LOG_LIMIT = 128
SUMMARY_LABELS = ("Asked", "Done", "Result", "Open items")
USAGE_LABELS = (
    "Mode",
    "Planner",
    "Claude",
    "Codex",
    "Elapsed",
    "Claude usage",
    "Codex usage",
    "Fix rounds",
    "Vibe reviews",
)


class Refused(ValueError):
    """Fixed diagnostic safe for the console."""


def now():
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def directory(path, *, create=False):
    if create:
        path.mkdir(exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or session_host.is_reparse_point(info):
        raise Refused("Launcher directory is unsafe.")


def regular(info):
    return stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not session_host.is_reparse_point(info)


def read_regular(path, limit, *, since_ns=0):
    before = path.lstat()
    if not regular(before) or before.st_size > limit or before.st_mtime_ns < since_ns:
        raise Refused("Launcher file is unsafe, stale or oversized.")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    # O_NONBLOCK prevents a swapped-in FIFO from blocking before fstat on Linux.
    with os.fdopen(os.open(path, flags | getattr(os, "O_NONBLOCK", 0)), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not regular(opened) or not os.path.samestat(before, opened):
            raise Refused("Launcher file changed while being checked.")
        body = stream.read(limit + 1)
        after = path.lstat()
        if (
            not regular(after)
            or not os.path.samestat(opened, after)
            or (after.st_mtime_ns, after.st_size) != (before.st_mtime_ns, before.st_size)
            or len(body) != after.st_size
            or len(body) > limit
        ):
            raise Refused("Launcher file changed while being checked.")
    return body


def atomic(path, body):
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(body)
            stream.flush()
            os.fsync(stream.fileno())
        except BaseException:
            stream.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save(path, data):
    atomic(path, (json.dumps(data, ensure_ascii=True, indent=2) + "\n").encode("ascii"))


@contextmanager
def claim(root):
    # All task IDs share the same checkout. Keep the OS lock on a stable file
    # until both the process outcome and the handoff have been recorded.
    runs = root / "runs"
    directory(runs, create=True)
    records = runs / "task-launcher"
    directory(records, create=True)
    lock = records / "writer.lock"
    try:
        info = lock.lstat()
    except FileNotFoundError:
        pass
    else:
        if not regular(info):
            raise Refused("Launcher claim file is unsafe.")
    with lock.open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt

                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Refused("A launcher already holds the clone writer claim.") from None
        yield records


class Record:
    def __init__(self, path, data):
        self.path = path
        self.data = data

    def update(self, **fields):
        self.data.update(fields)
        save(self.path / "state.json", self.data)

    @classmethod
    def named(cls, records, run_id):
        if not TOKEN.fullmatch(run_id):
            raise Refused("Launcher marker is invalid.")
        path = records / run_id
        directory(path)
        data = json.loads(read_regular(path / "state.json", 65536))
        if data["run_id"] != run_id or not TASK.fullmatch(data["task"]):
            raise Refused("Launcher marker is invalid.")
        return cls(path, data)

    @classmethod
    def load(cls, records):
        marker = records / "active.json"
        try:
            data = json.loads(read_regular(marker, 1024))
        except FileNotFoundError:
            return None
        record = cls.named(records, data["run_id"])
        if record.data["previous"] is not None:
            previous = cls.named(records, record.data["previous"])
            if previous.data["status"] != "abandoned":
                previous.update(status="abandoned", replacement=record.data["run_id"])
        return record

    @classmethod
    def start(cls, records, task, fields, previous=None):
        run_id = uuid4().hex
        path = records / run_id
        path.mkdir()
        record = cls(path, {})
        stamp = datetime.now(UTC)
        record.update(
            run_id=run_id,
            task=task,
            started_at=stamp.isoformat(),
            clone_run=stamp.strftime("%Y-%m-%dT%H%M") + "_" + task + "-" + run_id,
            previous=None if previous is None else previous.data["run_id"],
            fix_count=0 if previous is None else previous.data["fix_count"],
            session=None,
            active_ms=0,
            paused_ms=0,
            status="prepared",
            segment=None,
            **fields,
        )
        save(records / "active.json", {"run_id": run_id})
        if previous is not None:
            previous.update(status="abandoned", replacement=run_id)
        return record


class OutputLog:
    """Bounded safe event list, with space reserved for the final disposition."""

    def __init__(self, record):
        self.path = record.path / "output.json"
        if self.path.exists():
            self.data = json.loads(read_regular(self.path, 65536))
        else:
            self.data = {"run_id": record.data["run_id"], "events": [], "truncated": False}
        self.data.update(started_at=record.data["started_at"], updated_at=now(), exit=None)
        save(self.path, self.data)

    def event(self, status):
        events = self.data["events"]
        if len(events) < LOG_LIMIT:
            events.append({"at": now(), "status": status})
        elif not self.data["truncated"]:
            self.data["truncated"] = True
        else:
            return
        save(self.path, self.data)

    def finish(self, status, code, *, truncated=False):
        self.data["truncated"] |= truncated
        self.data.update(updated_at=now(), status=status, exit=code)
        save(self.path, self.data)


def fresh_folder(clone, name):
    runs = clone / "runs"
    try:
        directory(runs)
    except FileNotFoundError:
        return
    try:
        (runs / name).lstat()
    except FileNotFoundError:
        return
    raise Refused("Expected clone run folder already exists.")


def checked_summary(clone, record):
    name = record.data["clone_run"]
    expected = r"\d{4}-\d{2}-\d{2}T\d{4}_" + re.escape(record.data["task"] + "-" + record.data["run_id"])
    if not re.fullmatch(expected, name):
        raise Refused("Expected clone run folder is invalid.")
    summary = clone / "runs" / name / "summary.md"
    with ExitStack() as stack:
        for folder in (clone, clone / "runs", summary.parent):
            directory(folder)
            stack.enter_context(session_checks.pin_directory(folder))
        body = read_regular(summary, SUMMARY_LIMIT, since_ns=record.data["summary_since_ns"])
    text = body.decode("utf-8")
    if "\0" in text:
        raise Refused("Task summary is malformed.")
    lines = text.splitlines()
    if len(lines) < 6 or any(
        not line.startswith(f"{label}: ") or not line[len(label) + 2 :].strip()
        for label, line in zip(SUMMARY_LABELS, lines, strict=False)
    ):
        raise Refused("Task summary is malformed.")
    rest = "\n".join(lines[4:]).lstrip("\n")
    if not rest.startswith("## Usage\n"):
        raise Refused("Task summary is malformed.")
    usage = {}
    for line in rest.splitlines()[1:]:
        if line.startswith("## "):
            raise Refused("Task summary is malformed.")
        if line.startswith("- "):
            label, _, value = line[2:].partition(": ")
            if label in USAGE_LABELS:
                if label in usage or not value.strip():
                    raise Refused("Task summary is malformed.")
                usage[label] = value.strip()
    if usage.keys() != set(USAGE_LABELS) or usage["Mode"] not in ("normal", "budget"):
        raise Refused("Task summary is malformed.")
    return body
