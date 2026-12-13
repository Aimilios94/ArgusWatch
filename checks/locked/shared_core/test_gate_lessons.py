"""Lesson enforcement and best-effort audit writes in the trusted gate."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime

import pytest

from scripts import core_events, core_gate, gate, generate_core, lesson_evidence

PASS = "GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok\n"
CORE = "CORE PASS checked=1 stale=0 pending=0\n"
TESTS = "tests/test_example.py::test_pass PASSED [100%]\n=== 1 passed in 0.1s ===\n"
LESSON = "- 2026-12-13 · Missed a test · Verify the change · id=L-20261213-99 rev=1 model=gpt-6.2-sol type="
OLD = "2026-12-12"
GOOD = 'reason="Awaiting the approved regression" next-review=2027-01-01'


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, encoding="utf-8").strip()


def commit(root):
    git(root, "add", ".")
    git(root, "commit", "-qm", "Gate fixture")
    return git(root, "rev-parse", "HEAD")


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def ledger(root, text=""):
    write(root, "docs/LESSONS.md", f"# LESSONS\n\n{text}\n")


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    root, run = tmp_path / "candidate", tmp_path / "trusted-run"
    root.mkdir()
    git(root, "init", "-q", "--initial-branch=fixture")
    git(root, "config", "user.email", "test@example.invalid")
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "commit.gpgsign", "false")
    write(root, ".gitignore", "/runs/\n")
    write(root, "shared_core/lessons/applied.md", "# Applied lessons\n")
    ledger(root)
    base = commit(root)
    git(root, "update-ref", "refs/remotes/github/master", base)
    monkeypatch.setattr(core_gate, "compare", lambda _: core_gate.Check({"guide": "a" * 64}))
    monkeypatch.setattr(gate, "ruff", lambda *_: [])
    monkeypatch.setattr(gate, "run_windows", lambda *_: (TESTS, 0))
    monkeypatch.setattr(gate, "run_linux", lambda *_: (TESTS, 0))

    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 13, tzinfo=UTC)

    monkeypatch.setattr(lesson_evidence, "datetime", FixedClock)
    return root, run


def invoke(root, run, *args, core=True, installed=False):
    return gate.main(
        ["--checkout", str(root), "--run", str(run), *([core_gate.REQUIRE_FLAG, "fresh"] if core else []), *args],
        installed=installed,
    )


def test_bad_new_lesson_fails_only_core_aware_gate(checkout, capsys):
    root, run = checkout
    ledger(root, LESSON + "test")
    commit(root)
    assert invoke(root, run, core=False) == 0
    assert capsys.readouterr().out == PASS
    assert invoke(root, run, "--scope", "docs/*") == 1
    output = capsys.readouterr()
    message = "LESSON FAIL L-20261213-99: Missing verified evidence or a concrete reason and next-review date."
    assert output.out == CORE + message + "\n" + PASS.replace("PASS", "FAIL")
    assert output.err == ""
    assert message in (run / "gate_failures.md").read_text(encoding="utf-8")
    assert json.loads((root / "runs/gate/last.json").read_bytes())["result"] == "FAIL"
    assert not (root / "docs/learning/alarms.md").exists()


@pytest.mark.parametrize("old", [False, True])
def test_good_or_untouched_expired_preserves_gate_protocol(checkout, capsys, old):
    root, run = checkout
    ledger(root, LESSON + "test " + (GOOD.replace("2027-01-01", OLD) if old else GOOD))
    starting = commit(root)
    if old:
        git(root, "update-ref", "refs/remotes/github/master", starting)
        write(root, "docs/example.md", "An unrelated addition.\n")
        commit(root)
    assert invoke(root, run) == 0
    assert capsys.readouterr().out == CORE + PASS
    assert set(json.loads((root / "runs/gate/last.json").read_bytes())) == {
        "result",
        "head",
        "dirty",
        "time",
        "checkout",
        "win",
        "linux",
        "ruff",
        "newline",
        "scope",
        "locked",
        "parity",
        "core",
    }
    assert set(json.loads((run / "core-result.json").read_bytes())) == {"commit", "invocation", "core"}
    assert not (root / "docs/learning/alarms.md").exists()


@pytest.mark.parametrize("reachable", [True, False])
def test_gate_verifies_cited_prior_and_uses_merge_base(checkout, capsys, reachable):
    root, run = checkout
    git(root, "branch", "feature")
    ledger(root, LESSON + "test " + GOOD)
    canonical_tip = commit(root)
    git(root, "update-ref", "refs/remotes/github/master", canonical_tip)
    git(root, "checkout", "-q", "feature")
    path = "docs/learning/expertise/claude-builder.md"
    action = "- action: Verify the change.\n- builder: Check it.\n- coder: Link it.\n- reviewer: Review it.\n- relay: Report it."
    write(root, path, "## Closeout\nProve the assertion.\n")
    directive = "shared_core/lessons/applied.md"
    write(root, directive, "# Applied lessons\n\n## L-20261213-99\n" + action + "\n")
    implementing = commit(root)
    prior = implementing if reachable else canonical_tip
    digest = hashlib.sha256(b"Prove the assertion.").hexdigest()
    proof = hashlib.sha256(action.encode()).hexdigest()
    ledger(
        root,
        LESSON + f'expertise evidence="{path}#Closeout@{prior}:{digest};{directive}#L-20261213-99@{prior}:{proof}"',
    )
    commit(root)
    assert invoke(root, run) == int(not reachable)
    output = capsys.readouterr().out
    if reachable:
        assert output == CORE + PASS
    else:
        assert output == CORE + "LESSON FAIL: invalid lesson input or checker error.\n" + PASS.replace("PASS", "FAIL")


@pytest.mark.parametrize("problem", ["malformed", "checker-error", "revised"])
def test_gate_fails_invalid_check(checkout, capsys, monkeypatch, problem):
    root, run = checkout
    if problem == "malformed":
        write(root, "docs/LESSONS.md", "Invalid log.\n")
    elif problem == "revised":
        ledger(root, LESSON + "test " + GOOD)
        git(root, "update-ref", "refs/remotes/github/master", commit(root))
        ledger(root, LESSON.replace("rev=1", "rev=2") + "test")
    else:
        ledger(root, LESSON + "test " + GOOD)

        def fail(*args, **kwargs):
            raise RuntimeError("internal detail")

        monkeypatch.setattr(lesson_evidence, "report", fail)
    commit(root)
    assert invoke(root, run) == 1
    message = (
        "LESSON FAIL L-20261213-99: Missing verified evidence or a concrete reason and next-review date."
        if problem == "revised"
        else "LESSON FAIL: invalid lesson input or checker error."
    )
    output = capsys.readouterr().out
    assert output == CORE + message + "\n" + PASS.replace("PASS", "FAIL")
    assert not (root / "docs/learning/alarms.md").exists()


@pytest.mark.parametrize(
    ("change", "proof", "error"),
    [
        ("legacy-date", "reason", "A reworded lesson needs verified evidence."),
        ("legacy-date", "verified", ""),
        ("legacy-date", "wrong-digest", "Wrong digest for expertise evidence."),
        ("legacy-tags", "reason", ""),
        ("tagged-event", "reason", "A reworded lesson needs verified evidence."),
        ("tagged-tags", "reason", ""),
        ("merge", "reason", "A reworded lesson needs verified evidence."),
        ("addition", "reason", ""),
    ],
)
def test_reworded_lesson_needs_verified_evidence(checkout, capsys, change, proof, error):
    root, run = checkout
    wording, tags = LESSON.rsplit(" · ", 1)
    old = wording
    if change.startswith("tagged-"):
        old = LESSON + "expertise " + GOOD
        tags = tags.replace("rev=1", "rev=2")
    if change == "merge":
        old += "\n- 2026-12-12 · Skipped review · Recheck the diff"
    ledger(root, old)
    base = commit(root)
    git(root, "update-ref", "refs/remotes/github/master", base)

    if change == "legacy-date":
        wording = wording.replace("2026-12-13", "2026-12-12")
    elif change == "tagged-event":
        wording = wording.replace("Missed a test", "Missed the Linux test")
    elif change in {"merge", "addition"}:
        wording = wording.replace("Verify the change", "Verify the change and recheck the diff")
    if change == "addition":
        wording = old + "\n" + wording

    details = GOOD
    if proof != "reason":
        path = "docs/learning/expertise/claude-builder.md"
        directive = "shared_core/lessons/applied.md"
        action = "- action: Keep the old wording.\n- builder: Check it.\n- coder: Keep it.\n- reviewer: Review it.\n- relay: Report it."
        write(root, path, "## Closeout\nKeep the old wording.\n")
        write(root, directive, "# Applied lessons\n\n## L-20261213-99\n" + action + "\n")
        digest = hashlib.sha256(b"Keep the old wording.").hexdigest() if proof == "verified" else "0" * 64
        action_digest = hashlib.sha256(action.encode()).hexdigest()
        details = f'evidence="{path}#Closeout@diff:{digest};{directive}#L-20261213-99@diff:{action_digest}"'
    ledger(root, f"{wording} · {tags}expertise {details}")
    commit(root)

    code = int(bool(error))
    assert invoke(root, run) == code
    gate_output = CORE + (f"LESSON FAIL L-20261213-99: {error}\n" + PASS.replace("PASS", "FAIL") if error else PASS)
    assert capsys.readouterr().out == gate_output
    assert lesson_evidence.main(["--root", str(root), "--base", base]) == code
    lesson = json.loads(capsys.readouterr().out)["lessons"][0]
    if error:
        assert lesson == {"id": "L-20261213-99", "status": "failed", "error": error}
    else:
        assert lesson["status"] == ("applied" if proof == "verified" else "pending")


def test_rewording_pairs_tagged_lessons_by_id(checkout, capsys):
    root, run = checkout
    tagged = LESSON + "expertise " + GOOD
    legacy = "- 2026-12-12 · Skipped review · Recheck the diff"
    addition = LESSON.replace("L-20261213-99", "L-20261213-98").replace("Missed a test", "Missed a platform")
    addition += "expertise " + GOOD
    ledger(root, tagged + "\n" + legacy)
    git(root, "update-ref", "refs/remotes/github/master", commit(root))

    ledger(root, tagged + "\n" + legacy + "\n" + addition)
    commit(root)
    assert invoke(root, run) == 0
    assert capsys.readouterr().out == CORE + PASS

    replacement = legacy + " · " + tagged.rsplit(" · ", 1)[1].replace("rev=1", "rev=2")
    ledger(root, replacement + "\n" + addition)
    commit(root)
    assert invoke(root, run) == 1
    assert capsys.readouterr().out == (
        CORE
        + "LESSON FAIL L-20261213-99: A reworded lesson needs verified evidence.\n"
        + "LESSON FAIL L-20261213-98: A reworded lesson needs verified evidence.\n"
        + PASS.replace("PASS", "FAIL")
    )


@pytest.mark.parametrize("operation", ["gate", "generate", "double-failure"])
def test_failed_event_write_recorded_without_changing_result(checkout, capsys, monkeypatch, operation):
    root, run = checkout
    ledger(root, LESSON + "test " + GOOD)
    head = commit(root)

    def fail(*args, **kwargs):
        raise OSError("private detail")

    monkeypatch.setattr(core_events, "record", fail)
    ledger_path = root / "runs/gate/core-event-failures.jsonl"
    if operation == "double-failure":
        ledger_path.mkdir(parents=True)
    if operation == "generate":
        monkeypatch.setattr(generate_core, "generate", lambda *args, **kwargs: 0)
        assert generate_core.main(["--root", str(root), "--write", "--run", str(run)]) == 0
    else:
        assert invoke(root, run) == 0
    output = capsys.readouterr()
    assert output.out == ("" if operation == "generate" else CORE + PASS)
    if operation == "double-failure":
        assert output.err == "CORE instrumentation unavailable.\nCORE instrumentation failure log unavailable.\n"
    else:
        assert output.err == "CORE instrumentation unavailable.\n"
        (line,) = ledger_path.read_bytes().splitlines()
        record = json.loads(line)
        assert set(record) == {"utc", "head", "run", "operation"}
        assert datetime.fromisoformat(record["utc"]).utcoffset().total_seconds() == 0
        assert record["run"] == "trusted-run"
        assert record["head"] == head
        if operation == "gate":
            assert record["operation"] == "fresh"
        else:
            assert len(record["operation"]) == 32


def test_installed_gate_records_event_failure_in_trusted_root(checkout, capsys, monkeypatch, tmp_path):
    root, run = checkout
    trusted = tmp_path / "main"
    trusted.mkdir()
    monkeypatch.setattr(gate, "ROOT", trusted)

    def fail(*args, **kwargs):
        raise OSError("private detail")

    monkeypatch.setattr(core_events, "record", fail)
    assert invoke(root, run, installed=True) == 0
    assert capsys.readouterr().out == CORE + PASS
    assert not (root / "runs/gate/core-event-failures.jsonl").exists()
    record = json.loads((trusted / "runs/gate/core-event-failures.jsonl").read_bytes())
    assert record["run"] == "trusted-run"
    assert record["operation"] == "fresh"
