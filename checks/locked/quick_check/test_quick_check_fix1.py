"""Regression tests for quick-check timeouts and protected rename paths."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from scripts import quick_check, tree_run

FOOTER = "Quick check only: the full gate per PR still runs."


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True).stdout.strip()


def put(repo, path, text):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8", newline="\n")
    return file


def set_base(repo):
    git(repo, "add", "--all")
    git(repo, "commit", "-m", "Fixture")
    git(repo, "update-ref", "refs/remotes/github/master", git(repo, "rev-parse", "HEAD").decode("ascii"))


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "feat/quick")
    git(tmp_path, "config", "user.name", "Quick Check Test")
    git(tmp_path, "config", "user.email", "quick-check@example.invalid")
    git(tmp_path, "config", "commit.gpgsign", "false")
    put(tmp_path, ".gitignore", "runs/\n__pycache__/\n")
    return tmp_path


def process_alive(pid):
    if os.name == "nt":
        output = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout
        return any(line.split('","')[1:2] == [str(pid)] for line in output.splitlines())
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        state = Path(f"/proc/{pid}/stat").read_bytes().rpartition(b")")[2].split()[0]
    except FileNotFoundError:
        return not sys.platform.startswith("linux")
    return state != b"Z"


@pytest.mark.parametrize(("tool", "constant"), [("ruff", "RUFF_TIMEOUT_S"), ("pytest", "PYTEST_TIMEOUT_S")])
def test_sleeping_tool_fails_and_kills_its_process_tree(repo, monkeypatch, capsys, tool, constant):
    put(repo, "runs/.keep", "")
    put(repo, "ruff.py", "")
    put(repo, "pytest.py", "")
    put(
        repo,
        f"{tool}.py",
        "import os, subprocess, sys, time\n"
        "from pathlib import Path\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(5)'])\n"
        "Path('runs/pids.txt').write_bytes(f'{os.getpid()} {child.pid}'.encode('ascii'))\n"
        "time.sleep(3)\n",
    )
    set_base(repo)
    put(repo, "checks/test_change.py", "pass\n")
    monkeypatch.setattr(quick_check, constant, 1, raising=False)

    assert quick_check.main([], root=repo) == 1
    assert capsys.readouterr().out.splitlines() == [
        f"QUICK FAIL: {tool} timed out after 1 seconds",
        "QUICK FAIL",
        FOOTER,
    ]
    log = (repo / "runs/session/stages.jsonl").read_bytes().splitlines()
    assert len(log) == 1
    assert json.loads(log[0])["result"] == "QUICK FAIL"
    parent, child = map(int, (repo / "runs/pids.txt").read_bytes().split())
    assert not process_alive(parent)
    deadline = time.monotonic() + 1
    while process_alive(child) and time.monotonic() < deadline:
        time.sleep(0.02)
    assert not process_alive(child)


@pytest.mark.parametrize(
    ("slow_tool", "diagnostic"),
    [
        ("ruff", "QUICK FAIL: ruff timed out after 120 seconds"),
        ("pytest", "QUICK FAIL: pytest timed out after 900 seconds"),
    ],
)
def test_logging_failure_during_timeout_keeps_fail_and_uses_configured_deadlines(
    repo, monkeypatch, capsys, slow_tool, diagnostic
):
    put(repo, "ruff.py", "")
    put(repo, "pytest.py", "")
    set_base(repo)
    put(repo, "checks/test_change.py", "pass\n")
    calls = []
    elapsed = {"ruff": 120, "pytest": 900}
    elapsed[slow_tool] += 1

    def run(command, *, cwd, check, timeout):
        assert cwd == repo
        assert check is False
        tool = command[2]
        calls.append((tool, timeout))
        if elapsed[tool] > timeout:
            raise subprocess.TimeoutExpired(command, timeout)
        return subprocess.CompletedProcess(command, 0)

    def cannot_log(*args):
        raise OSError("private")

    monkeypatch.setattr(tree_run, "run", run)
    monkeypatch.setattr(quick_check, "append_record", cannot_log)
    assert quick_check.main([], root=repo) == 1
    assert calls == [("ruff", 120), ("pytest", 900)]
    assert capsys.readouterr().out.splitlines() == [
        diagnostic,
        "LOGGING FAILED: could not access stage files.",
        "QUICK FAIL",
        FOOTER,
    ]


@pytest.mark.parametrize(
    ("returncode", "output"),
    [(None, "Could not start check tool.\n"), (3, "")],
)
def test_tree_runner_preserves_launch_and_exit_failures(repo, monkeypatch, capsys, returncode, output):
    put(repo, "ruff.py", "")

    def run(command, *, cwd, check, timeout):
        assert cwd == repo
        assert check is False
        assert timeout == 120
        if returncode is None:
            raise FileNotFoundError("private")
        return subprocess.CompletedProcess(command, returncode)

    monkeypatch.setattr(tree_run, "run", run)
    assert quick_check.run_tool(repo, [sys.executable, "-m", "ruff", "check"]) == (returncode or 1)
    assert capsys.readouterr().out == output


def test_protected_rename_paths_stay_changed_without_blob_reads_or_copies(repo, monkeypatch):
    moves = [
        ("old/.env", "new/plain-env"),
        ("old/.env.local", "new/plain-local"),
        ("old/sub/.ENV.prod", "new/plain-prod"),
        ("old/sub/.eNv-test/nested/old.txt", "new/plain-nested"),
        ("old/plain-env", "new/.env"),
        ("old/plain-local", "new/.env.local"),
        ("old/plain-prod", "new/sub/.ENV.prod"),
        ("old/plain-nested", "new/sub/.ENV-test/nested/new.txt"),
        ("old/normal.env.txt", "new/normal.env.txt"),
    ]
    for old, _ in moves:
        put(repo, old, f"Synthetic fixture for {old}\n" * 10)
    set_base(repo)
    for old, new in moves:
        target = repo / new
        target.parent.mkdir(parents=True, exist_ok=True)
        (repo / old).rename(target)

    blob_reads = []
    copied = []
    original_git = quick_check.git
    original_copy = quick_check.shutil.copyfile

    def track_git(root, *args):
        if args[:2] == ("cat-file", "blob"):
            blob_reads.append(args[2])
        return original_git(root, *args)

    def track_copy(source, target):
        copied.append(source.relative_to(repo).as_posix())
        return original_copy(source, target)

    monkeypatch.setattr(quick_check, "git", track_git)
    monkeypatch.setattr(quick_check.shutil, "copyfile", track_copy)
    changed = quick_check.changed_paths(repo)
    assert sorted(blob_reads) == sorted(
        [":old/plain-env", ":old/plain-local", ":old/plain-prod", ":old/plain-nested", ":old/normal.env.txt"]
    )
    assert sorted(copied) == sorted(
        ["new/plain-env", "new/plain-local", "new/plain-prod", "new/plain-nested", "new/normal.env.txt"]
    )
    assert changed == {path for move in moves[:-1] for path in move} | {"new/normal.env.txt"}
