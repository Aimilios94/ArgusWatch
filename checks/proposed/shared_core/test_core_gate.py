"""Trusted checker parity and host gate protocols."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import core_gate, gate, generate_core, session_checks, shared_core

REPO = Path(__file__).resolve().parents[3]
COMMIT = "a" * 40
BASE = "b" * 40
TEST_OUTPUT = "tests/test_example.py::test_pass PASSED [100%]\n=== 1 passed in 0.1s ===\n"
FULL = "GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok"
CORE = "CORE PASS checked=10 stale=0 pending=0"
REVIEW = shared_core.REVIEW_PATH
COMMAND = ".claude/commands/end-session.md"


def read_json(path):
    return json.loads(path.read_bytes())


@pytest.fixture
def candidate(tmp_path):
    root = tmp_path / "candidate"
    shutil.copytree(REPO / "shared_core", root / "shared_core")
    shutil.copytree(REPO / "docs/learning/expertise", root / "docs/learning/expertise")
    assert generate_core.generate(root, write=True, report=lambda _: None) == 0
    for target in shared_core.OUTPUT_ROLES:
        if target.startswith(core_gate.INSTALL_PREFIX):
            install = root / ".claude/commands" / Path(target).name
            install.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / target, install)
    return root


@pytest.fixture
def raw(monkeypatch, candidate, tmp_path):
    directory = tmp_path / "trusted-run"
    monkeypatch.setattr(gate, "changed_files", lambda *_: ([], False))
    monkeypatch.setattr(gate, "_git", lambda *_: COMMIT)
    monkeypatch.setattr(gate, "ruff", lambda *_: [])
    monkeypatch.setattr(gate, "run_windows", lambda *_: (TEST_OUTPUT, 0))
    monkeypatch.setattr(gate, "run_linux", lambda *_: (TEST_OUTPUT, 0))

    def invoke(*args):
        return gate.main(["--checkout", str(candidate), "--run", str(directory), *args])

    return invoke, directory


def test_repository_current():
    result = core_gate.compare(REPO, installed=False)
    assert result.record()["checked"] == 10
    assert not result.drift
    assert not result.invalid


@pytest.mark.parametrize("route", [(), ("--linux-only",), ("--scope", "docs/learning/*")])
@pytest.mark.parametrize(
    ("case", "path", "reason", "counts"),
    [
        ("missing", REVIEW, "missing", "stale=1 pending=0"),
        ("hash", REVIEW, "hash", "stale=1 pending=0"),
        ("body", REVIEW, "body", "stale=1 pending=0"),
        ("obsolete", "old-core.txt", "obsolete", "stale=1 pending=0"),
        ("obsolete", "docs/prompts/reviewer/old-core.bin", "obsolete", "stale=1 pending=0"),
        ("missing", COMMAND, "missing", "stale=0 pending=1"),
        ("body", COMMAND, "body", "stale=0 pending=1"),
    ],
)
def test_stale_matrix(raw, candidate, capsys, route, case, path, reason, counts):
    target = candidate / path
    if case == "missing":
        target.unlink()
    elif case == "hash":
        data = target.read_bytes()
        start = data.index(b"sha256=") + len(b"sha256=")
        target.write_bytes(data[:start] + b"0" * 64 + data[start + 64 :])
    elif case == "body":
        target.write_bytes(target.read_bytes() + b"edited outside the core\n")
    else:
        target.write_bytes((candidate / REVIEW).read_bytes())
        assert generate_core.generate(candidate) == 1
        capsys.readouterr()
    invoke, run = raw
    assert invoke(core_gate.REQUIRE_FLAG, "fresh-id", *route) == 1
    output = capsys.readouterr().out
    assert f"CORE FAIL checked=10 {counts}\nGATE FAIL " in output
    assert f"path={path}" in output
    assert f"reason={reason}" in output
    assert path in (run / "gate_failures.md").read_text(encoding="utf-8")
    assert "edited outside the core" not in output
    assert ("action=migrate_shared_core.ps1" in output) == path.startswith(".claude/")
    evidence = read_json(run / core_gate.EVIDENCE)
    assert evidence["core"]["status"] == "FAIL"
    assert evidence["commit"] == COMMIT
    assert evidence["invocation"] == "fresh-id"


def test_candidate_root(raw, candidate, capsys):
    scripted = candidate / "scripts"
    scripted.mkdir()
    (scripted / "core_gate.py").write_bytes(b"raise AssertionError('candidate code ran')\n")
    invoke, _ = raw
    assert invoke(core_gate.REQUIRE_FLAG, "fresh") == 0
    assert capsys.readouterr().out == f"{CORE}\n{FULL}\n"
    (candidate / "shared_core/index.toml").unlink()
    assert invoke(core_gate.REQUIRE_FLAG, "fresh-again") == 1
    assert "CORE FAIL checked=0 stale=0 pending=0\n" in capsys.readouterr().out


@pytest.fixture
def host(candidate, tmp_path):
    root, clone, checkout = [tmp_path / name for name in ("main", "clone", "gate")]
    root.mkdir()
    clone.mkdir()
    directory = root / "runs/host" / COMMIT
    directory.mkdir(parents=True)
    review = {
        "commit": COMMIT,
        "completed": True,
        "clean": True,
        "counts": {"low": 0, "medium": 0, "high": 0},
        "findings": [],
    }
    (directory / "review.json").write_bytes(json.dumps(review).encode())

    def invoke(*opts, core=False, evidence="current", code=0):
        def runner(command, **_):
            stdout = ""
            exit_code = 0
            match command[:2]:
                case ["git", "fetch"]:
                    stdout = f"* {BASE} {COMMIT} FETCH_HEAD"
                case ["git", "rev-parse"]:
                    stdout = COMMIT
                case ["git", "for-each-ref"]:
                    stdout = f"refs/remotes/github/master commit {BASE}"
                case ["git", "ls-remote"]:
                    stdout = f"{BASE} refs/remotes/github/master"
                case ["git", "merge-base"]:
                    stdout = BASE
                case ["git", "diff"]:
                    stdout = b""
                case ["git", "worktree"]:
                    checkout.mkdir()
                case ["docker", "run"]:
                    (checkout / ".venv-linux/bin").mkdir(parents=True)
            if str(root / "scripts/gate.py") in command:
                assert ("--internal-core-run" in command) == core
                partial = "--linux-only" in command
                stdout = (
                    FULL.replace("PASS win=1/0/0", "PARTIAL win=skipped").replace("parity=ok", "parity=n/a")
                    if partial
                    else FULL
                )
                if core:
                    pos = command.index(core_gate.REQUIRE_FLAG)
                    assert command[pos + 2] == "--scope"
                    path = directory / core_gate.EVIDENCE
                    assert not path.exists()
                    invocation = command[pos + 1]
                    record = core_gate.compare(candidate).record()
                    payload = {"commit": COMMIT, "invocation": invocation, "core": record}
                    if evidence == "replay":
                        payload["invocation"] = "previous"
                    elif evidence == "wrong-head":
                        payload["commit"] = BASE
                    elif evidence == "incomplete":
                        payload["core"]["digests"].pop(REVIEW)
                    if evidence != "missing":
                        path.write_bytes(json.dumps(payload).encode())
                    stdout = f"{CORE}\n{stdout}"
                stdout += "\n"
                exit_code = code
            return subprocess.CompletedProcess(command, exit_code, stdout, "")

        return session_checks.main(
            ["gate", "--branch", "feat/shared-core", *opts],
            root,
            clone,
            lambda _: None,
            checkout=checkout,
            runner=runner,
            require_core=core,
        )

    return invoke, directory


@pytest.mark.parametrize("core", [False, True])
def test_receipt_protocol(raw, host, capsys, candidate, core):
    run_raw, raw_directory = raw
    run_host, host_directory = host
    assert run_raw(*([core_gate.REQUIRE_FLAG, "fresh"] if core else [])) == 0
    assert capsys.readouterr().out == (f"{CORE}\n" if core else "") + f"{FULL}\n"
    state = read_json(candidate / "runs/gate/last.json")
    assert ("core" in state) == core
    assert (raw_directory / core_gate.EVIDENCE).exists() == core
    assert run_host("--full", core=core) == 0
    assert capsys.readouterr().out == f"{FULL}\n{COMMIT}\n" + (f"{CORE}\n" if core else "")
    receipt = {"commit": COMMIT, "line": FULL}
    if core:
        receipt["core"] = state["core"]
    assert read_json(host_directory / "full_gate.json") == receipt


@pytest.mark.parametrize("evidence", ["missing", "replay", "wrong-head", "incomplete"])
def test_required_gate_refuses_invalid_evidence(host, capsys, evidence):
    invoke, directory = host
    (directory / core_gate.EVIDENCE).write_bytes(b"previous")
    (directory / "full_gate.json").write_bytes(b"previous")
    assert invoke("--full", core=True, evidence=evidence) == 1
    assert capsys.readouterr().out == f"GATE FAIL\n{COMMIT}\nCORE FAIL reason=invalid-evidence\n"
    assert not (directory / "full_gate.json").exists()


@pytest.mark.parametrize("case", ["partial", "nonzero", "drift", "docs-only"])
def test_required_gate_outcomes(host, candidate, capsys, case):
    invoke, directory = host
    options = [] if case == "partial" else ["--full"]
    if case == "docs-only":
        options.append("--docs-only")
    if case == "drift":
        (candidate / COMMAND).unlink()
    assert invoke(*options, core=True, code=int(case in ("nonzero", "drift"))) == int(case in ("nonzero", "drift"))
    output = capsys.readouterr().out.splitlines()
    assert output[1] == COMMIT
    assert output[2] == ("CORE FAIL checked=10 stale=0 pending=1" if case == "drift" else CORE)
    receipt = directory / "full_gate.json"
    assert receipt.exists() == (case == "docs-only")
    if case == "docs-only":
        assert read_json(receipt)["docs_only"] is True
    if case == "partial":
        assert output[0].startswith("GATE PARTIAL")


def test_accepted_location_precedes_core_status(host, capsys):
    invoke, directory = host
    location = "source.py:42"
    review_path = directory / "review.json"
    review = read_json(review_path)
    review["clean"] = False
    review["counts"]["medium"] = 1
    review["findings"] = [{"severity": "medium", "location": location}]
    review_path.write_bytes(json.dumps(review).encode())
    assert invoke("--full", "--accept-finding", location, core=True) == 0
    assert capsys.readouterr().out == f"{FULL}\n{COMMIT}\naccepted: {location}\n{CORE}\n"
    assert read_json(directory / "full_gate.json")["accepted"] == [location]


@pytest.mark.parametrize(("size", "accepted"), [(8192, True), (8193, False)])
def test_evidence_size_limit(tmp_path, size, accepted):
    invocation = "fresh"
    record = {
        "status": "PASS",
        "checked": len(shared_core.OUTPUT_ROLES),
        "stale": 0,
        "pending": 0,
        "digests": dict.fromkeys(shared_core.OUTPUT_ROLES, "a" * 64),
    }
    payload = json.dumps({"commit": COMMIT, "invocation": invocation, "core": record}).encode("utf-8")
    path = tmp_path / core_gate.EVIDENCE
    path.write_bytes(payload.ljust(size))
    assert path.stat().st_size == size
    assert core_gate.read_evidence(path, COMMIT, invocation) == (record if accepted else None)


def test_scope_refusal_prints_no_core(raw, monkeypatch, capsys):
    invoke, run = raw
    monkeypatch.setattr(gate, "changed_files", lambda *_: (["outside.py"], False))
    assert invoke(core_gate.REQUIRE_FLAG, "fresh", "--scope", "docs/*") == 1
    assert capsys.readouterr().out == FULL.replace("PASS", "FAIL").replace("scope=ok", "scope=1") + "\n"
    assert not (run / core_gate.EVIDENCE).exists()
