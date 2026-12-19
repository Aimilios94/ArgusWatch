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
UNSAFE_FILE = "Launcher file is unsafe, stale or oversized."
UNSAFE_SUMMARY = "Task summary is stale or redirected."
USAGE_HEADING = "## Usage"
MODE = re.compile(r"(normal|budget)(?: (?:\([^\n]+\)|[-–—]\s*\S.*))?")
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


def read_regular(path, limit, *, since_ns=0, unsafe=UNSAFE_FILE, prefix=False):
    before = path.lstat()
    if not regular(before) or before.st_mtime_ns < since_ns:
        raise Refused(unsafe)
    if not prefix and before.st_size > limit:
        raise Refused(UNSAFE_FILE)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    # O_NONBLOCK prevents a swapped-in FIFO from blocking before fstat on Linux.
    with os.fdopen(os.open(path, flags | getattr(os, "O_NONBLOCK", 0)), "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not regular(opened) or not os.path.samestat(before, opened):
            raise Refused("Launcher file changed while being checked.")
        body = stream.read(limit if prefix else limit + 1)
        after = path.lstat()
        if (
            not regular(after)
            or not os.path.samestat(opened, after)
            or (after.st_mtime_ns, after.st_size) != (before.st_mtime_ns, before.st_size)
            or len(body) != min(after.st_size, limit)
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
        return cls.named(records, data["run_id"])

    def activate(self):
        save(self.path.parent / "active.json", {"run_id": self.data["run_id"]})

    @classmethod
    def start(cls, records, task, fields, previous=None, *, status="prepared"):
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
            status=status,
            segment=None,
            **fields,
        )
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

    def finish(self, status, code, *, truncated=False, failure_reason=None):
        self.data["truncated"] |= truncated
        self.data.update(updated_at=now(), status=status, exit=code, failure_reason=failure_reason)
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


def read_summary(clone, record, *, evidence=False):
    name = record.data["clone_run"]
    expected = r"\d{4}-\d{2}-\d{2}T\d{4}_" + re.escape(record.data["task"] + "-" + record.data["run_id"])
    if not re.fullmatch(expected, name):
        raise Refused("Expected clone run folder is invalid.")
    summary = clone / "runs" / name / "summary.md"
    try:
        with ExitStack() as stack:
            for folder in (clone, clone / "runs", summary.parent):
                try:
                    directory(folder)
                    stack.enter_context(session_checks.pin_directory(folder))
                except (Refused, session_checks.Refused):
                    raise Refused(UNSAFE_SUMMARY) from None
            return read_regular(
                summary,
                SUMMARY_LIMIT,
                since_ns=0 if evidence else record.data["summary_since_ns"],
                unsafe=UNSAFE_SUMMARY,
                prefix=evidence,
            )
    except FileNotFoundError:
        raise Refused("Task summary file is missing.") from None
    except OSError:
        raise Refused(UNSAFE_SUMMARY) from None


def preserve_refused_summary(clone, record):
    try:
        body = read_summary(clone, record, evidence=True)
    except Refused:
        # A missing or redirected file cannot be copied safely. The state
        # still retains the refusal reason.
        return
    atomic(record.path / "summary.refused.md", body)


def validated_summary(clone, record):
    body = read_summary(clone, record)
    encoding_error = "Task summary must be valid UTF-8 and contain no NUL bytes."
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        raise Refused(encoding_error) from None
    if "\0" in text:
        raise Refused(encoding_error)
    lines = text.splitlines()
    if len(lines) < len(SUMMARY_LABELS) or any(
        not line.startswith(f"{label}: ") or not line[len(label) + 2 :].strip()
        for label, line in zip(SUMMARY_LABELS, lines, strict=False)
    ):
        raise Refused("Task summary has a missing or empty required label in its first four lines.")
    rest = "\n".join(lines[len(SUMMARY_LABELS) :]).lstrip("\n").splitlines()
    if not rest or rest[0] != USAGE_HEADING:
        raise Refused("Task summary requires a ## Usage heading immediately after its four label lines.")
    if USAGE_HEADING in rest[1:]:
        raise Refused("Task summary has more than one ## Usage heading.")
    usage = {}
    for line in rest[1:]:
        if line.startswith("## "):
            break
        if line.startswith("- "):
            label, _, value = line[2:].partition(": ")
            if label in USAGE_LABELS:
                if label in usage:
                    raise Refused("Task summary has a duplicate Usage label.")
                usage[label] = value.strip()
    if any(not usage.get(label) for label in USAGE_LABELS):
        raise Refused("Task summary has a missing or empty Usage label.")
    mode = MODE.fullmatch(usage["Mode"])
    if mode is None:
        raise Refused("Task summary Mode must be normal or budget, with an optional note after a space.")
    return body, mode[1]


def checked_summary(clone, record):
    return validated_summary(clone, record)[0]
