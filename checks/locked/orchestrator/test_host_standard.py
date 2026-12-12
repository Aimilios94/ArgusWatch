"""Standard host gate and review contracts. External tools are simulated."""

import builtins
import io
import json
import os
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from scripts import gate, session_checks
from scripts.session_host import check_clone

from . import test_session_checks as locked_checks

host = locked_checks.host
COMMIT = locked_checks.COMMIT
BRANCH = "feat/standard"
GATE_LINE = "GATE PASS win=1/0/0"
DOC_SCOPE = {"docs/STATUS.md", "docs/USAGE.md", "DECISIONS.md", "docs/LESSONS.md", "docs/learning/*"}
HIGH, MEDIUM, LOW = "app.py:3 (load)", "jobs.py:8-11", "doc.md:1"
ENV_REFUSAL = (
    "GATE REFUSED no Linux venv in this checkout; use: "
    "uv run --no-env-file python scripts/session_host.py gate --branch <branch> --full\n"
)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("size", [200, 201])
def test_review_finding_bounds(host, size):
    invoke, _, replies, _, directory = host
    # The first location is exactly 300 Unicode characters, the next has 301.
    location = "é" * 298 + ":1"
    lines = [f"SEVERITY: medium | {location}   | first", f"low | {location}X | second"]
    lines.extend(f"high | core.py:{i} | issue" for i in range(3, size + 1))
    replies["review"] = "\r\n".join(lines)
    assert invoke("review", BRANCH) == 0
    data = read_json(directory / "review.json")
    assert data["counts"] == {"high": size - 2, "medium": 1, "low": 1}
    assert data["completed"] is True and data["clean"] is False
    assert data["findings"] == [
        {"severity": "medium", "location": location},
        {"severity": "low", "location": location},
        *({"severity": "high", "location": f"core.py:{i}"} for i in range(3, 201)),
    ]


@pytest.mark.parametrize("case", ["empty-list", "invalid-line", "nonzero-exit", "preflight"])
def test_review_records_completion_and_parsed_lines(host, case):
    invoke, _, replies, _, directory = host
    findings = []
    if case in {"invalid-line", "nonzero-exit"}:
        replies["review"] = f"low | {LOW} | typo"
        findings = [{"severity": "low", "location": LOW}]
    if case == "invalid-line":
        replies["review"] += "\nhigh | broken.py:0 | invalid"
    elif case == "nonzero-exit":
        replies["exit"] = 1
    elif case == "preflight":
        replies["help"] = b""
    completed = case == "empty-list"
    assert invoke("review", BRANCH) == int(not completed)
    data = read_json(directory / "review.json")
    assert data["completed"] is completed
    assert data["findings"] == findings


def review_record(directory):
    directory.mkdir(parents=True, exist_ok=True)
    data = {
        "commit": COMMIT,
        "clean": False,
        "completed": True,
        "counts": {"high": 1, "medium": 1, "low": 1},
        "findings": [
            {"severity": "high", "location": HIGH},
            {"severity": "low", "location": LOW},
            {"severity": "medium", "location": MEDIUM},
        ],
    }
    (directory / "review.json").write_bytes(json.dumps(data).encode())


def test_full_gate_accepts_exact_locations(host, capsys):
    invoke, _, _, clone, directory = host
    review_record(directory)
    assert invoke("gate", BRANCH, "--full", "--accept-finding", MEDIUM, "--accept-finding", HIGH) == 0
    assert read_json(directory / "full_gate.json") == {"commit": COMMIT, "line": GATE_LINE, "accepted": [MEDIUM, HIGH]}
    expected = f"{GATE_LINE}\n{COMMIT}\naccepted: {MEDIUM}; {HIGH}\n"
    assert capsys.readouterr().out == expected
    assert (directory / "summary.txt").read_text(encoding="utf-8") == expected
    assert (clone / "runs/host" / f"{COMMIT}.txt").read_text(encoding="utf-8") == expected


@pytest.mark.parametrize(
    ("size", "location", "exit_code"),
    [(200, MEDIUM, 0), (201, MEDIUM, 1), (1, "é" * 299 + ":1", 1)],
    ids=["200-findings", "201-findings", "301-character-location"],
)
def test_full_gate_accepts_only_bounded_stored_findings(host, capsys, size, location, exit_code):
    invoke, calls, _, _, directory = host
    data = {
        "commit": COMMIT,
        "clean": False,
        "completed": True,
        "counts": {"high": 0, "medium": 1, "low": size - 1},
        "findings": [
            *({"severity": "low", "location": f"doc.md:{i}"} for i in range(1, size)),
            {"severity": "medium", "location": location},
        ],
    }
    directory.mkdir(parents=True)
    (directory / "review.json").write_bytes(json.dumps(data).encode())

    assert invoke("gate", BRANCH, "--full", "--accept-finding", location) == exit_code
    receipt = directory / "full_gate.json"
    if exit_code == 0:
        assert read_json(receipt) == {"commit": COMMIT, "line": GATE_LINE, "accepted": [location]}
    else:
        assert capsys.readouterr().out == (
            f"GATE FAIL {COMMIT}\nFull gate requires a completed review with findings for this commit.\n"
        )
        assert all(call[0] == "git" for call in calls)
        assert not receipt.exists()


def test_accepted_review_still_requires_passing_gate(host, capsys):
    invoke, _, replies, _, directory = host
    review_record(directory)
    replies["gate_exit"] = 1
    assert invoke("gate", BRANCH, "--full", "--accept-finding", HIGH, "--accept-finding", MEDIUM) == 1
    assert capsys.readouterr().out == f"GATE FAIL\n{COMMIT}\n"
    assert not (directory / "full_gate.json").exists()


def test_truncated_finding_location_cannot_be_accepted(host, capsys):
    invoke, _, replies, _, directory = host
    prefix = "é" * 298 + ":1"
    original = prefix + "X"
    replies["review"] = f"high | {prefix} | exact boundary"
    assert invoke("review", BRANCH) == 0
    assert invoke("gate", BRANCH, "--full", "--accept-finding", prefix) == 0

    replies["review"] = f"high | {original} | truncated"
    assert invoke("review", BRANCH) == 0
    assert read_json(directory / "review.json")["findings"] == [{"severity": "high", "location": prefix}]
    capsys.readouterr()
    for location in (prefix, original):
        assert invoke("gate", BRANCH, "--full", "--accept-finding", location) == 1
        assert capsys.readouterr().out == f"GATE FAIL {COMMIT}\nTruncated finding location cannot be accepted.\n"
        assert not (directory / "full_gate.json").exists()


def test_long_accept_list_prints_every_location(host, capsys):
    invoke, _, _, clone, directory = host
    locations = ["a" * 294 + f".py:{i:02}" for i in range(10, 77)]
    data = {
        "commit": COMMIT,
        "clean": False,
        "completed": True,
        "counts": {"high": 67, "medium": 0, "low": 0},
        "findings": [{"severity": "high", "location": location} for location in locations],
    }
    directory.mkdir(parents=True)
    (directory / "review.json").write_bytes(json.dumps(data).encode())
    flags = [arg for location in locations for arg in ("--accept-finding", location)]
    assert invoke("gate", BRANCH, "--full", *flags) == 0
    assert "accepted: " + "; ".join(locations) in capsys.readouterr().out.splitlines()
    assert read_json(directory / "full_gate.json")["accepted"] == locations
    for path in (directory / "summary.txt", clone / "runs/host" / f"{COMMIT}.txt"):
        assert len(path.read_text(encoding="utf-8")) <= 20_000


@pytest.mark.parametrize(
    ("case", "accept", "reason"),
    [
        ("unaccepted-high", [MEDIUM], "Unaccepted high or medium finding."),
        ("unaccepted-medium", [HIGH], "Unaccepted high or medium finding."),
        ("near-miss", [HIGH, MEDIUM + " "], "Unaccepted high or medium finding."),
        ("stale", [HIGH, MEDIUM, "gone.py:7"], "Accepted location matches no high or medium finding."),
        ("low-only-match", [HIGH, MEDIUM, LOW], "Accepted location matches no high or medium finding."),
        ("incomplete", [HIGH, MEDIUM], "Full gate requires a completed review with findings for this commit."),
        ("wrong-commit", [HIGH, MEDIUM], "Full gate requires a completed review with findings for this commit."),
        ("missing-findings", [HIGH, MEDIUM], "Full gate requires a completed review with findings for this commit."),
        ("omitted-high", [HIGH, MEDIUM], "Full gate requires a completed review with findings for this commit."),
    ],
)
def test_accept_refusals(host, case, accept, reason, capsys):
    invoke, calls, _, _, directory = host
    review_record(directory)
    path = directory / "review.json"
    data = read_json(path)
    if case == "incomplete":
        data["completed"] = False
    elif case == "wrong-commit":
        data["commit"] = "b" * 40
    elif case == "missing-findings":
        del data["findings"]
    elif case == "omitted-high":
        # The receipt is full, and one further high location was cut.
        data["counts"].update(high=2, low=198)
        data["findings"] += [{"severity": "low", "location": LOW}] * 197
    path.write_bytes(json.dumps(data).encode())
    receipt = directory / "full_gate.json"
    receipt.write_bytes(json.dumps({"commit": COMMIT, "line": GATE_LINE}).encode())
    flags = [arg for location in accept for arg in ("--accept-finding", location)]
    assert invoke("gate", BRANCH, "--full", *flags) == 1
    assert capsys.readouterr().out == f"GATE FAIL {COMMIT}\n{reason}\n"
    assert all(call[0] == "git" for call in calls)
    assert not receipt.exists()


def test_default_full_gate_requires_clean_review(host, capsys):
    invoke, _, _, _, directory = host
    review_record(directory)
    assert invoke("gate", BRANCH, "--full") == 1
    assert capsys.readouterr().out == f"GATE FAIL {COMMIT}\nFull gate requires a clean review of this commit.\n"
    assert not (directory / "full_gate.json").exists()
    legacy = {"commit": COMMIT, "clean": True, "counts": {"high": 0, "medium": 0, "low": 3}}
    (directory / "review.json").write_bytes(json.dumps(legacy).encode())
    assert invoke("gate", BRANCH, "--full") == 0
    assert read_json(directory / "full_gate.json") == {"commit": COMMIT, "line": GATE_LINE}
    assert capsys.readouterr().out == f"{GATE_LINE}\n{COMMIT}\n"


@pytest.mark.parametrize(
    ("flags", "reason"),
    [
        (["--accept-finding", HIGH], "--accept-finding requires --full."),
        (["--docs-only"], "--docs-only requires --full."),
        (["--full", "--docs-only", "--accept-finding", HIGH], "--docs-only and --accept-finding cannot be combined."),
    ],
    ids=["accept-without-full", "docs-without-full", "docs-and-accept"],
)
def test_invalid_gate_modes(host, flags, reason, capsys):
    invoke, calls, _, _, directory = host
    assert invoke("gate", BRANCH, *flags) == 1
    assert capsys.readouterr() == ("", reason + "\n")
    assert calls == []
    assert not (directory / "full_gate.json").exists()


@pytest.fixture
def docs_gate(tmp_path):
    root, clone, checkout = (tmp_path / name for name in ("main", "clone", "gate"))

    def git(directory, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=t@example.invalid", *map(str, args)],
            cwd=directory,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    git(tmp_path, "init", "-b", "feat/seed", root)
    (root / "app.py").write_bytes(b"pass\n")
    git(root, "add", ".")
    git(root, "commit", "-m", "base")
    git(tmp_path, "clone", "--local", root, clone)
    git(clone, "switch", "-c", BRANCH)
    # A two-dot diff against master would wrongly include this file.
    (root / "main-only.py").write_bytes(b"pass\n")
    git(root, "add", ".")
    git(root, "commit", "-m", "master moved")
    git(root, "update-ref", "refs/remotes/github/master", "HEAD")
    git(clone, "fetch", str(root), "refs/remotes/github/master:refs/remotes/github/master")

    calls = []

    def runner(command, *, check, **kw):
        if command[0] == "git":
            return subprocess.run(command, check=check, **kw)
        calls.append(command)
        if command[0] == "docker":
            (checkout / ".venv-linux/bin").mkdir(parents=True)
            return subprocess.CompletedProcess(command, 0, "", "")
        assert str(root / "scripts/gate.py") in command
        return subprocess.CompletedProcess(command, 0, GATE_LINE, "")

    def invoke(*flags):
        git(clone, "add", "-A")
        git(clone, "commit", "-m", "candidate")
        head = git(clone, "rev-parse", "HEAD")
        code = session_checks.main(
            ["gate", "--branch", BRANCH, "--full", "--docs-only", *flags],
            root,
            clone,
            check_clone,
            checkout=checkout,
            runner=runner,
        )
        return code, root / "runs/host" / head

    return clone, invoke, calls


def test_docs_only_full_gate_scopes_the_raw_gate(docs_gate, capsys):
    clone, invoke, calls = docs_gate
    for name in ("docs/STATUS.md", "docs/USAGE.md", "DECISIONS.md", "docs/LESSONS.md", "docs/learning/nested/a b.md"):
        path = clone / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"updated\n")
    code, directory = invoke()
    assert code == 0
    assert not (directory / "review.json").exists()
    assert read_json(directory / "full_gate.json") == {"commit": directory.name, "line": GATE_LINE, "docs_only": True}
    assert capsys.readouterr().out.splitlines()[:2] == [GATE_LINE, directory.name]
    command = calls[-1]
    assert Path(command[1]).name == "gate.py" and "--linux-only" not in command
    scope = []
    for arg in command[command.index("--scope") + 1 :]:
        if arg.startswith("--"):
            break
        scope.append(arg)
    assert set(scope) == DOC_SCOPE


@pytest.mark.parametrize("change", ["docs/PLAN.md", "docs/learning-old/row.md", "delete-code", "rename-code"])
def test_docs_only_refuses_outside_changes(docs_gate, change, capsys):
    clone, invoke, calls = docs_gate
    allowed = clone / "docs/STATUS.md"
    allowed.parent.mkdir()
    if change == "rename-code":
        (clone / "app.py").rename(allowed)
    else:
        allowed.write_bytes(b"updated\n")
        if change == "delete-code":
            (clone / "app.py").unlink()
        else:
            outside = clone / change
            outside.parent.mkdir(parents=True, exist_ok=True)
            outside.write_bytes(b"out of scope\n")
    code, directory = invoke("--scope", "*")
    assert code == 1
    assert capsys.readouterr().out == f"GATE FAIL {directory.name}\nDocs-only gate has out-of-scope changes.\n"
    assert calls == []
    assert not (directory / "full_gate.json").exists()


@pytest.fixture
def env_checkout(tmp_path, monkeypatch):
    placeholder = tmp_path / ".env"
    placeholder.touch()

    def forbid_env(opener):
        def guarded(file, *args, **kwargs):
            if not isinstance(file, int):
                assert Path(os.fsdecode(file)).absolute() != placeholder, "gate opened .env"
            return opener(file, *args, **kwargs)

        return guarded

    for module in (os, io, builtins):
        monkeypatch.setattr(module, "open", forbid_env(module.open))
    return tmp_path


@pytest.mark.parametrize("flags", [[], ["--linux-only"]], ids=["full", "linux-only"])
def test_raw_gate_refuses_before_any_process(env_checkout, monkeypatch, capsys, flags):
    if flags:
        (env_checkout / ".venv/Scripts").mkdir(parents=True)
        (env_checkout / ".venv-linux/Scripts").mkdir(parents=True)
    spawn = Mock(side_effect=AssertionError("gate attempted to start a process before refusing"))
    monkeypatch.setattr(subprocess, "Popen", spawn)
    monkeypatch.setattr(gate.tree_run, "run", spawn)
    assert gate.main(["--checkout", str(env_checkout), *flags]) == 2
    assert capsys.readouterr() == (ENV_REFUSAL, "")
    spawn.assert_not_called()


@pytest.mark.parametrize("venv", [".venv-linux", ".venv"])
def test_raw_gate_with_linux_venv_runs_normally(env_checkout, venv, monkeypatch, capsys):
    (env_checkout / venv / "bin").mkdir(parents=True)
    result = "x.py::test_a PASSED  [100%]\n===== 1 passed in 0.01s =====\n"
    monkeypatch.setattr(gate, "changed_files", lambda *_: ([], False))
    monkeypatch.setattr(gate, "_git", lambda *_: COMMIT)
    monkeypatch.setattr(gate, "run_linux", lambda *_: (result, 0))
    monkeypatch.setattr(gate, "run_windows", lambda *_: (result, 0))
    flags = ["--linux-only"] if venv == ".venv" else []
    assert gate.main(["--checkout", str(env_checkout), *flags]) == 0
    status = "PARTIAL win=skipped" if flags else "PASS win=1/0/0"
    parity = "n/a" if flags else "ok"
    assert (
        capsys.readouterr().out == f"GATE {status} linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity={parity}\n"
    )
