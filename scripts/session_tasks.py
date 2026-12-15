"""Maintain the dashboard's session state in the trusted main checkout."""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

MAIN = Path("C:/Projects/ArgusWatch")
BRANCH_ROOT = Path("C:/Worktrees/ArgusWatch-codex")
BASE = "refs/remotes/github/master"
TASK_LIMIT = 40
TEXT_LIMIT = 60
FILE_LIMIT = 64 * 1024
STATES = ("todo", "current", "done")
KINDS = ("planned", "extra")
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
MERGE = re.compile(r"Merge pull request #([1-9][0-9]*)(?: from .+)?")
GATE_PASS = re.compile(r"GATE PASS win=\d+/0/\d+ linux=\d+/0/\d+ ruff=ok newline=ok scope=ok locked=ok parity=ok")
CLOSE_LISTS = ("done", "findings", "lessons", "harness_changes")
CLOSE_COUNTS = ("owner_minutes", "next_asks")


class Refused(ValueError):
    """Fixed diagnostic for refused input or paths."""


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(1, "Invalid command.\n")


def plain(root, path):
    """Check each component for links, junctions and special files."""
    relative = path.relative_to(root)
    if ".." in relative.parts or any(
        ":" in part or part.endswith((".", " ")) or Path(part).is_reserved() for part in relative.parts
    ):
        raise Refused("Unsafe path.")
    if root.resolve() != root.absolute():
        raise Refused("Unsafe path.")
    for candidate in (root, *reversed(path.parents[: len(relative.parts) - 1]), path):
        try:
            info = candidate.lstat()
        except FileNotFoundError:
            continue
        if (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or not (stat.S_ISDIR(info.st_mode) if candidate != path else stat.S_ISREG(info.st_mode))
            or (candidate == path and info.st_nlink != 1)
        ):
            raise Refused("Unsafe path.")


def atomic_write(path, data, *, exclusive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            if exclusive:
                os.link(temporary, path)
            else:
                temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


@contextmanager
def runs_lock(root, directory):
    path = root / "runs" / directory / "writer.lock"
    plain(root, path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as stream:
        if os.name == "nt":
            import msvcrt

            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        yield


def read_json(path, *, missing=False):
    try:
        if not stat.S_ISREG(path.stat().st_mode):
            raise Refused("Invalid JSON file.")
        with path.open("rb") as stream:
            body = stream.read(FILE_LIMIT + 1)
    except FileNotFoundError:
        if missing:
            return None
        raise Refused("JSON file unavailable.") from None
    if len(body) > FILE_LIMIT:
        raise Refused("JSON file exceeds 64 KiB.")
    try:
        return json.loads(body.decode("utf-8"))
    except (ValueError, RecursionError):
        raise Refused("Invalid JSON file.") from None


def saved_json(root, path):
    plain(root, path)
    return read_json(path, missing=True)


def event_json(root, path):
    try:
        return saved_json(root, path)
    except (OSError, Refused):
        return None


def save(root, path, data):
    if not path.is_relative_to(root / "runs"):
        raise Refused("Unsafe path.")
    plain(root, path)
    body = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    if len(body) > FILE_LIMIT:
        # Compact input may fit even if pretty printing would exceed the limit.
        body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(body) > FILE_LIMIT:
        raise Refused("JSON file exceeds 64 KiB.")
    atomic_write(path, body)


def line(value, limit=None):
    if (
        not isinstance(value, str)
        or not value.strip()
        or any(not char.isprintable() for char in value)
        or (limit is not None and len(value) > limit)
    ):
        raise Refused("Invalid text.")
    return value


def lines(value):
    if not isinstance(value, list) or len(value) > TASK_LIMIT:
        raise Refused("Invalid list.")
    return [line(item) for item in value]


def positive(value):
    return type(value) is int and value > 0


def validate_session(data):
    if (
        not isinstance(data, dict)
        or data.keys() != {"session", "tasks", "waiting"}
        or not isinstance(data["tasks"], list)
        or len(data["tasks"]) > TASK_LIMIT
    ):
        raise Refused("Invalid session.")
    line(data["session"])
    lines(data["waiting"])
    ids = set()
    for task in data["tasks"]:
        if (
            not isinstance(task, dict)
            or not {"id", "text", "state", "kind"} <= task.keys()
            or task.keys() - {"id", "text", "state", "kind", "pr", "branch", "gate", "review", "codex_run"}
            or not positive(task["id"])
            or task["id"] in ids
            or task["state"] not in STATES
            or task["kind"] not in KINDS
            or ("pr" in task and not positive(task["pr"]))
            or any(key in task and type(task[key]) is not bool for key in ("gate", "review"))
            or (any(task.get(key) for key in ("gate", "review")) and "branch" not in task)
        ):
            raise Refused("Invalid task.")
        if "branch" in task and (
            not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]*", line(task["branch"])) or ".." in task["branch"]
        ):
            raise Refused("Invalid branch.")
        if "codex_run" in task and not re.fullmatch(r"[a-f0-9]{32}", line(task["codex_run"])):
            raise Refused("Invalid Codex run ID.")
        line(task["text"], TEXT_LIMIT)
        ids.add(task["id"])
    if sum(task["state"] == "current" for task in data["tasks"]) > 1:
        raise Refused("Invalid session.")
    return data


def validate_close(data):
    if not isinstance(data, dict) or data.keys() != {*CLOSE_LISTS, *CLOSE_COUNTS, "next_session"}:
        raise Refused("Invalid closeout.")
    for key in CLOSE_LISTS:
        lines(data[key])
    for key in CLOSE_COUNTS:
        if type(data[key]) is not int or data[key] < 0:
            raise Refused("Invalid closeout.")
    line(data["next_session"])
    return data


def git(root, *args, timeout=30):
    return (
        subprocess.run(
            ["git", "-C", str(root), *args],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=True,
        )
        .stdout.decode("utf-8", errors="replace")
        .strip()
    )


def merged_prs(root):
    try:
        subjects = git(root, "log", "--first-parent", "--merges", "--format=%s", BASE)
    except (OSError, subprocess.SubprocessError):
        return None
    return {int(match[1]) for subject in subjects.splitlines() if (match := MERGE.fullmatch(subject))}


def branch_events(root, branch_root, branch):
    try:
        head = git(branch_root, "rev-parse", "--verify", f"refs/heads/{branch}^{{commit}}")
    except (OSError, subprocess.SubprocessError):
        return False, False
    if not OID.fullmatch(head):
        return False, False
    directory = root / "runs/host" / head
    gate = event_json(root, directory / "full_gate.json")
    review = event_json(root, directory / "review.json")
    passed = (
        isinstance(gate, dict)
        and gate.get("commit") == head
        and isinstance(gate.get("line"), str)
        and GATE_PASS.fullmatch(gate["line"]) is not None
    )
    clean = (
        isinstance(review, dict)
        and review.get("commit") == head
        and review.get("completed") is True
        and review.get("clean") is True
    )
    return passed, clean


def codex_finished(root, run_id):
    directory = root / "runs/task-launcher" / run_id
    state = event_json(root, directory / "state.json")
    if not isinstance(state, dict) or state.get("run_id") != run_id or state.get("status") != "completed":
        return False
    summary = directory / "summary.md"
    try:
        plain(root, summary)
        return summary.is_file() and summary.stat().st_size > 0
    except (OSError, Refused):
        return False


def tick(root, branch_root, merged):
    path = root / "runs/session/tasks.json"
    with runs_lock(root, "session"):
        data = saved_json(root, path)
        if data is None and not path.exists():
            return {"session": "Session", "tasks": [], "waiting": []}, []
        validate_session(data)
        automatic, branch_results, changed = [], {}, False
        for task in data["tasks"]:
            branch, pr, run = task.get("branch"), task.get("pr"), task.get("codex_run")
            if branch and branch not in branch_results:
                branch_results[branch] = branch_events(root, branch_root, branch)
            passed, clean = branch_results.get(branch, (False, False))
            if passed and pr and merged is not None and pr not in merged:
                automatic.append(f"merge PR #{pr}")
            if task["state"] == "done":
                continue
            if (
                (merged is not None and pr in merged)
                or (task.get("gate") and passed)
                or (task.get("review") and clean)
                or (run and codex_finished(root, run))
            ):
                task["state"] = "done"
                changed = True
        if changed:
            save(root, path, data)
        return data, list(dict.fromkeys(automatic))


def latest_close(root):
    directory = root / "runs/session/closed"
    plain(root, directory / "placeholder")
    if not directory.exists():
        return None
    dates = sorted(path for path in directory.iterdir() if re.fullmatch(r"\d{4}-\d{2}-\d{2}\.json", path.name))
    if not dates:
        return None
    path = dates[-1]
    datetime.strptime(path.stem, "%Y-%m-%d")
    return path.stem, validate_close(saved_json(root, path))


def output(data):
    text = json.dumps(data, ensure_ascii=False, indent=2)
    encoding = sys.stdout.encoding or "utf-8"
    print(text.encode(encoding, errors="replace").decode(encoding))


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--main-root", type=Path, default=MAIN)
    parser.add_argument("--branch-root", type=Path)
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Parser)
    for command in ("start", "close"):
        commands.add_parser(command).add_argument("--file", type=Path, required=True)
    for command in ("done", "now"):
        commands.add_parser(command).add_argument("id", type=int)
    for command in ("extra", "wait"):
        commands.add_parser(command).add_argument("text")
    for command in ("clear", "show", "tick"):
        commands.add_parser(command)
    args = parser.parse_args(argv)
    root = args.main_root
    branch_root = args.branch_root or (BRANCH_ROOT if root == MAIN else root)
    path = root / "runs/session/tasks.json"
    try:
        if args.command == "tick":
            data, automatic = tick(root, branch_root, merged_prs(root))
            data["waiting"] = list(dict.fromkeys([*data["waiting"], *automatic]))
            output(data)
        else:
            with runs_lock(root, "session"):
                edit(args, root, path)
    except (Refused, OSError, UnicodeError) as error:
        print(str(error) if isinstance(error, Refused) else "Session state unavailable.", file=sys.stderr)
        return 1
    return 0


def edit(args, root, path):
    if args.command == "close":
        closeout = validate_close(read_json(args.file))
        date = datetime.now(UTC).date().isoformat()
        save(root, path.parent / "closed" / f"{date}.json", closeout)
        return
    if args.command == "start":
        save(root, path, validate_session(read_json(args.file)))
        return
    data = validate_session(saved_json(root, path))
    if args.command == "show":
        output(data)
        return
    if args.command in ("done", "now"):
        task = next((item for item in data["tasks"] if item["id"] == args.id), None)
        if task is None:
            raise Refused("Unknown task ID.")
        if args.command == "now":
            for item in data["tasks"]:
                if item["state"] == "current":
                    item["state"] = "todo"
        task["state"] = "done" if args.command == "done" else "current"
    elif args.command == "extra":
        task_id = max((item["id"] for item in data["tasks"]), default=0) + 1
        data["tasks"].append({"id": task_id, "text": args.text, "kind": "extra", "state": "todo"})
    elif args.command == "wait":
        data["waiting"].append(args.text)
    elif args.command == "clear":
        data["waiting"].clear()
    save(root, path, validate_session(data))


if __name__ == "__main__":
    sys.exit(main())
