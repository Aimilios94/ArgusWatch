"""Run a quick check and record stage times in the reviewed main checkout."""

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from . import tree_run
    from .github_base import BASE, MAIN
    from .session_tasks import Refused, atomic_write, plain, runs_lock
else:
    import tree_run
    from github_base import BASE, MAIN
    from session_tasks import Refused, atomic_write, plain, runs_lock

ROOT = Path(__file__).resolve().parents[1]
SESSION = "runs/session"
STAGES = ("quick_check", "review", "gate", "waiting_owner", "build", "fix", "brief", "lock")
ROTATE_AT = 2000
RUFF_TIMEOUT_S = 120
PYTEST_TIMEOUT_S = 900
FOOTER = "Quick check only: the full gate per PR still runs."
SOURCE_SUFFIXES = {".py", ".ps1", ".sh", ".cmd", ".bat", ".vbs", ".sql", ".mako", ".js", ".jsx", ".ts", ".tsx"}
RECORD_KEYS = {"date", "branch", "head", "stage", "seconds", "result"}
START_KEYS = {"date", "branch", "head"}


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, check=True).stdout


def diff_entries(fields):
    entries = iter(os.fsdecode(fields).split("\0")[:-1])
    for status in entries:
        old = next(entries)
        new = next(entries) if status.startswith(("R", "C")) else old
        yield status[0], old, new


def unindexed_renames(root, deleted, untracked):
    # Git's ordinary working-tree diff cannot see the untracked side of a move.
    # Compare only the possible endpoints without changing the checkout or index.
    if not deleted or not untracked:
        return set()
    with TemporaryDirectory() as folder:
        scratch = Path(folder)
        for side, paths in (("old", deleted), ("new", untracked)):
            (scratch / side).mkdir()
            for path in paths:
                if any(part.casefold().startswith(".env") for part in Path(path).parts):
                    continue
                source = root / path
                if side == "new" and (source.is_symlink() or not source.is_file()):
                    continue
                target = scratch / side / path
                target.parent.mkdir(parents=True, exist_ok=True)
                if side == "old":
                    target.write_bytes(git(root, "cat-file", "blob", f":{path}"))
                else:
                    shutil.copyfile(source, target)
        result = subprocess.run(
            ["git", "diff", "--no-index", "--no-ext-diff", "--name-status", "-z", "--find-renames", "old", "new"],
            cwd=scratch,
            capture_output=True,
            check=False,
        )
        if result.returncode not in (0, 1):
            result.check_returncode()
        return {old.removeprefix("old/") for status, old, _ in diff_entries(result.stdout) if status == "R"}


def changed_paths(root):
    changed = set()
    for revisions in ((f"{BASE}...HEAD",), ("--cached", "HEAD"), ()):
        fields = git(root, "diff", "--no-ext-diff", "--name-status", "-z", "--find-renames", *revisions, "--")
        deleted = set()
        for status, old, new in diff_entries(fields):
            if status == "R":
                changed.discard(old)
            if status == "D":
                deleted.add(old)
            changed.add(new)
    untracked = set(os.fsdecode(git(root, "ls-files", "--others", "--exclude-standard", "-z")).split("\0")[:-1])
    return (changed - unindexed_renames(root, deleted, untracked)) | untracked


def is_test(path):
    return path.suffix == ".py" and (path.name.startswith("test_") or path.name.endswith("_test.py"))


def is_source(path):
    return path.suffix.lower() in SOURCE_SUFFIXES or path.name == "Dockerfile"


def select_tests(root, changed):
    selected = {
        path for path in changed if is_test(Path(path)) and (root / path).is_file() and not (root / path).is_symlink()
    }
    sources = sorted(path for path in changed if is_source(Path(path)) and not is_test(Path(path)))
    missing = []
    if not sources:
        return sorted(selected), missing

    candidates = selected | {
        test.relative_to(root).as_posix()
        for test in (root / "checks").rglob("*.py")
        if is_test(test) and test.is_file() and not test.is_symlink()
    }
    tests = {path: (root / path).read_text(encoding="utf-8", errors="replace") for path in candidates}
    for source in sources:
        stem = Path(source).stem
        names = re.compile(r"(?<!\w)(?:" + re.escape(source) + "|" + re.escape(stem) + r")(?!\w)")
        covering = {
            path for path, body in tests.items() if Path(path).name.startswith(f"test_{stem}") or names.search(body)
        }
        selected.update(covering)
        if not covering:
            missing.append(source)
    return sorted(selected), missing


def now():
    return datetime.now(UTC)


def stage_start(root):
    return {
        "date": now().isoformat(),
        "branch": os.fsdecode(git(root, "rev-parse", "--abbrev-ref", "HEAD").strip()),
        "head": git(root, "rev-parse", "HEAD").strip().decode("ascii"),
    }


def timestamp(value):
    date = datetime.fromisoformat(value)
    if date.utcoffset() != timedelta(0):
        raise ValueError
    return date


def valid_identity(entry):
    return (
        isinstance(entry["branch"], str)
        and entry["branch"].isprintable()
        and isinstance(entry["head"], str)
        and entry["head"].isprintable()
    )


def load_open(root, path):
    plain(root, path)
    try:
        stages = json.loads(path.read_bytes())
    except FileNotFoundError:
        return {}
    if not isinstance(stages, dict):
        raise TypeError
    for stage, entry in stages.items():
        if (
            stage not in STAGES
            or not isinstance(entry, dict)
            or entry.keys() - {"end"} != START_KEYS
            or not valid_identity(entry)
        ):
            raise ValueError
        timestamp(entry["date"])
        if "end" in entry:
            timestamp(entry["end"])
    return stages


def read_records(root, path):
    plain(root, path)
    try:
        lines = path.read_bytes().splitlines()
    except FileNotFoundError:
        return [], []
    records = []
    for line in lines:
        record = json.loads(line)
        if not isinstance(record, dict) or record.keys() != RECORD_KEYS or not valid_identity(record):
            raise ValueError
        if (
            record["stage"] not in STAGES
            or type(record["seconds"]) not in (int, float)
            or not math.isfinite(record["seconds"])
            or record["seconds"] < 0
            or not isinstance(record["result"], str)
        ):
            raise ValueError
        timestamp(record["date"])
        records.append(record)
    return lines, records


def rotate(path, ended):
    archive = path.with_name(ended.strftime("stages-%Y%m%dT%H%M%S.%fZ.jsonl"))
    while archive.exists() or archive.is_symlink():
        ended += timedelta(microseconds=1)
        archive = path.with_name(ended.strftime("stages-%Y%m%dT%H%M%S.%fZ.jsonl"))
    path.rename(archive)


def stage_record(stage, started, ended, result):
    return {
        "date": ended.isoformat(),
        "branch": started["branch"],
        "head": started["head"],
        "stage": stage,
        "seconds": max(0.0, (ended - timestamp(started["date"])).total_seconds()),
        "result": result,
    }


def log_paths(session):
    return [session / "stages.jsonl", *sorted(session.glob("stages-*.jsonl"))]


def append_record(root, session, record):
    ended = now()
    path = session / "stages.jsonl"
    lines, _ = read_records(root, path)
    if len(lines) >= ROTATE_AT:
        rotate(path, ended)
        lines = []
    lines.append(json.dumps(record).encode("utf-8"))
    atomic_write(path, b"\n".join(lines) + b"\n")
    if len(lines) == ROTATE_AT:
        # The record is already written. A retry can rotate the full file
        # before the next append if this rotation fails.
        try:
            rotate(path, ended)
            atomic_write(path, b"")
        except OSError as error:
            log_failure(error)


def log_failure(error):
    if isinstance(error, subprocess.SubprocessError):
        reason = "could not read Git metadata."
    elif isinstance(error, (ValueError, TypeError, OverflowError, RecursionError)) and not isinstance(error, Refused):
        reason = "invalid stage JSON."
    else:
        reason = "could not access stage files."
    print(f"LOGGING FAILED: {reason}")


LOG_ERRORS = (OSError, ValueError, TypeError, OverflowError, RecursionError, subprocess.SubprocessError)


def save_open(path, opened):
    atomic_write(path, json.dumps(opened).encode("utf-8") + b"\n")


def stop_stage(root, path, opened, stage):
    started = opened[stage]
    retrying = "end" in started
    if not retrying:
        started["end"] = now().isoformat()
        save_open(path, opened)
    record = stage_record(stage, started, timestamp(started["end"]), "completed")
    session = path.parent
    if not retrying or not any(record in read_records(root, log)[1] for log in log_paths(session)):
        append_record(root, session, record)
    del opened[stage]
    save_open(path, opened)


def stage_command(root, action, stage):
    session = root / SESSION
    path = session / "stage-open.json"
    try:
        with runs_lock(root, "session"):
            opened = load_open(root, path)
            if action == "start":
                restarting = stage in opened
                opened[stage] = stage_start(root)
                save_open(path, opened)
                print(f"{'Restarted' if restarting else 'Started'} stage {stage}.")
            elif stage in opened:
                stop_stage(root, path, opened, stage)
                print(f"Stopped stage {stage}.")
            else:
                print(f"No open stage {stage}.")
                return 1
    except LOG_ERRORS as error:
        log_failure(error)
        return 1
    return 0


def report(root):
    session = root / SESSION
    if not session.exists() and not session.is_symlink():
        print("Overall waiting share: 0.0%")
        return 0
    totals = defaultdict(lambda: defaultdict(float))
    try:
        with runs_lock(root, "session"):
            for path in log_paths(session):
                _, records = read_records(root, path)
                for record in records:
                    totals[record["branch"]][record["stage"]] += record["seconds"]
    except LOG_ERRORS as error:
        log_failure(error)
        return 1

    overall_seconds = overall_waiting = 0.0
    for branch, stages in sorted(totals.items()):
        print(branch)
        for stage, seconds in sorted(stages.items()):
            print(f"  {stage}: {seconds:.3f} s")
        seconds = sum(stages.values())
        waiting = stages["waiting_owner"]
        overall_seconds += seconds
        overall_waiting += waiting
        print(f"  Waiting share: {waiting / seconds if seconds else 0:.1%}")
    print(f"Overall waiting share: {overall_waiting / overall_seconds if overall_seconds else 0:.1%}")
    return 0


def run_tool(root, command):
    timeouts = {"ruff": RUFF_TIMEOUT_S, "pytest": PYTEST_TIMEOUT_S}
    tool = command[2] if len(command) >= 3 and command[1] == "-m" else None
    timeout = timeouts.get(tool)
    try:
        return tree_run.run(command, cwd=root, check=False, timeout=timeout).returncode
    except subprocess.TimeoutExpired:
        print(f"QUICK FAIL: {tool} timed out after {timeout} seconds")
        return 1
    except OSError:
        print("Could not start check tool.")
        return 1


def check(root, dry_run):
    try:
        tests, missing = select_tests(root, changed_paths(root))
    except (OSError, subprocess.SubprocessError):
        print("Could not select changed tests.")
        return "QUICK FAIL"
    for path in missing:
        print(f"NO TESTS FOUND: {path if path.isprintable() else ascii(path)}")

    commands = [[sys.executable, "-m", "ruff", "check"]]
    if tests:
        commands.append([sys.executable, "-m", "pytest", "--", *(f"./{path}" for path in tests)])
    if dry_run:
        for command in commands:
            print(subprocess.list2cmdline(command))
        return None
    failures = [run_tool(root, command) for command in commands]
    if any(failures):
        return "QUICK FAIL"
    return "QUICK INCOMPLETE" if missing else "QUICK PASS"


def quick_check(root, dry_run):
    started = None
    if not dry_run:
        try:
            started = stage_start(root)
        except LOG_ERRORS as error:
            log_failure(error)
    try:
        result = check(root, dry_run)
    except KeyboardInterrupt:
        result = "QUICK FAIL"
    if started is not None:
        try:
            record = stage_record("quick_check", started, now(), result)
            with runs_lock(root, "session"):
                append_record(root, root / SESSION, record)
        except LOG_ERRORS as error:
            log_failure(error)
    if result is not None:
        print(result)
    print(FOOTER)
    return 0 if result in (None, "QUICK PASS") else 1


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid command. Use --help for usage.\n")


def main(argv=None, *, root=ROOT):
    parser = Parser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="show the quick check commands without running them")
    commands = parser.add_subparsers(dest="command")
    stage = commands.add_parser("stage")
    stage.add_argument("action", choices=("start", "stop"))
    stage.add_argument("name", choices=STAGES)
    commands.add_parser("report")
    args = parser.parse_args(argv)
    if args.dry_run and args.command:
        parser.error("Dry run applies to the quick check.")
    if not (root / ".git").is_dir() or (
        os.name == "nt" and root == ROOT and root != MAIN.resolve() and not args.dry_run
    ):
        print("Run from the main checkout.")
        return 1
    if args.command == "stage":
        return stage_command(root, args.action, args.name)
    if args.command == "report":
        return report(root)
    return quick_check(root, args.dry_run)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    raise SystemExit(main())
