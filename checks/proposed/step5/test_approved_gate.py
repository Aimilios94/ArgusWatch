"""Approval lifecycle tests with disposable Git repositories and a fake full gate."""

import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import approved_gate as helper
from scripts import session_checks

ROOT = Path(__file__).resolve().parents[3]
BRANCH = "feat/approved-lock"
BASE = "refs/remotes/github/master"
SOURCE = "checks/proposed/step5/test_move.py"
TARGET = "checks/locked/step5/test_move.py"
OTHER = "checks/locked/step5/test_other.py"
MOVED = b"from pathlib import Path\n\ndef test_location():\n    assert Path(__file__).parts[-3] == 'locked'\n"


def git(root, *argv):
    return (
        subprocess.run(["git", "-C", str(root), *argv], check=True, capture_output=True, timeout=30)
        .stdout.strip()
        .decode("utf-8")
    )


def put(root, path, value):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(value)


def commit(root, subject, *, stage=True):
    if stage:
        git(root, "add", "-A")
    git(root, "commit", "-qm", subject)
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    root = tmp_path / "main"
    root.mkdir()
    git(root, "init", "-qb", BRANCH)
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.test")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "core.hooksPath", str(root / "no-hooks"))
    git(root, "config", "commit.gpgsign", "false")
    put(root, ".gitignore", b"/runs/\n")
    put(root, "docs/LESSONS.md", b"# LESSONS\n")
    put(root, "shared_core/lessons/applied.md", b"# Applied lessons\n")
    put(root, "checks/locked/.keep", b"")
    for name in helper.SCRIPTS:
        path = f"scripts/{name}.py"
        put(root, path, (ROOT / path).read_bytes())
    git(root, "update-ref", BASE, commit(root, "base"))
    put(root, SOURCE, MOVED)
    commit(root, "propose check")
    return root


def prepare(root, *items):
    argv = ["prepare", "--branch", BRANCH]
    for source, target, replace in items or [(SOURCE, TARGET, False)]:
        argv.extend(("--move", f"{source}:{target}"))
        if replace:
            argv.append("--replace")
    return helper.main(argv, root=root)


def pending(root, capsys, *items):
    assert prepare(root, *items) == 0
    lines = capsys.readouterr().out.splitlines()
    ident = lines[0].removeprefix("Pending approval ")
    assert len(ident) == 32
    return ident, lines[1:]


def record(root, ident):
    return json.loads((root / "runs/approved-gate" / f"{ident}.json").read_bytes())


def approve(root, ident, quote="Yes, move the listed file."):
    return helper.main(["approve", "--id", ident, "--quote", quote], root=root)


def action(root, ident, name):
    return helper.main([name, "--id", ident], root=root)


def move(root, source=SOURCE, target=TARGET, replace=False):
    (root / target).parent.mkdir(parents=True, exist_ok=True)
    git(root, "mv", *(["-f"] if replace else []), source, target)


def fast_rehearsal(monkeypatch):
    monkeypatch.setattr(helper, "rehearse", lambda *_: None)


def test_lifecycle_rehearses_in_locked_copy_and_executes_rendered_argv(repo, capsys, monkeypatch):
    reviewed = git(repo, "rev-parse", "HEAD")
    base = git(repo, "rev-parse", BASE)
    ident, lines = pending(repo, capsys)
    assert lines[:2] == ["mkdir checks/locked/step5", f"git mv {SOURCE} {TARGET}"]
    argv = json.loads(lines[2].removeprefix("Gate argv: "))
    assert argv == [
        sys.executable,
        "-B",
        "scripts/session_host.py",
        "gate",
        "--branch",
        BRANCH,
        "--full",
        "--allow-locked",
        TARGET,
    ]
    assert (repo / SOURCE).read_bytes() == MOVED
    assert not (repo / TARGET).exists()
    assert git(repo, "status", "--short") == ""
    assert {path.name for path in (repo / "runs/approved-gate").iterdir()} == {ident + ".json"}
    assert record(repo, ident) == {
        "id": ident,
        "status": "pending",
        "branch": BRANCH,
        "base": base,
        "reviewed_head": reviewed,
        "moves": [{"source": SOURCE, "target": TARGET, "replace": False}],
        "quote": None,
        "candidate": None,
        "python": sys.executable,
    }

    calls = []

    def fake_gate(command, **kwargs):
        calls.append((command, kwargs))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(helper.tree_run, "run", fake_gate)
    assert action(repo, ident, "bind") == action(repo, ident, "execute") == 1
    assert calls == []
    quote = 'Yes. "$(literal)" • exact words'
    assert approve(repo, ident, quote) == 0
    assert record(repo, ident)["quote"] == quote
    assert record(repo, ident)["status"] == "approved"
    assert approve(repo, ident, "different text") == 1
    assert record(repo, ident)["quote"] == quote
    assert action(repo, ident, "execute") == 1
    assert calls == []
    move(repo)
    head = commit(repo, "lock check")
    assert action(repo, ident, "bind") == 0
    assert record(repo, ident)["candidate"] == head
    assert action(repo, ident, "execute") == 0
    [(command, options)] = calls
    assert command == argv
    assert options["cwd"] == repo
    assert options["shell"] is False
    assert options["stdin"] == options["stdout"] == options["stderr"] == subprocess.DEVNULL
    assert options["env"]["ARGUSWATCH_APPROVED_GATE"] == f"{base}:{head}"
    assert action(repo, ident, "execute") == 0
    assert len(calls) == 2


@pytest.mark.parametrize(
    ("source", "target", "replace"),
    [
        ("checks/proposed/step5", TARGET, False),
        (SOURCE, "checks/locked/step5", False),
        ("checks/proposed/*/test_move.py", TARGET, False),
        (SOURCE, "checks/locked/test_[ab].py", False),
        ("checks/proposed/step5/../step5/test_move.py", TARGET, False),
        ("/checks/proposed/step5/test_move.py", TARGET, False),
        ("C:/checks/proposed/step5/test_move.py", TARGET, False),
        ("checks/other/test_move.py", TARGET, False),
        (SOURCE, "checks/locked-extra/test_move.py", False),
        ("checks/proposed/step5/test_missing.py", TARGET, False),
        (SOURCE, TARGET, True),
        (SOURCE, OTHER, True),
        (SOURCE, "checks/locked/step5/nul.py", False),
        (SOURCE, "checks/locked/step5/nested/test_move.py", False),
    ],
)
def test_invalid_move_never_rehearses(repo, monkeypatch, source, target, replace):
    put(repo, "checks/locked/step5/.keep", b"")
    commit(repo, "make destination directory")
    git(repo, "update-ref", BASE, "HEAD")
    monkeypatch.setattr(helper, "rehearse", lambda *_: pytest.fail("invalid move reached rehearsal"))
    assert prepare(repo, (source, target, replace)) == 1
    assert not (repo / "runs").exists()
    assert (repo / SOURCE).read_bytes() == MOVED


@pytest.mark.parametrize("linked", [SOURCE, TARGET, "checks/locked/step5"])
def test_hardlinked_file_or_linked_parent_refused(repo, tmp_path, linked):
    path = repo / linked
    if linked == "checks/locked/step5":
        outside = tmp_path / "outside"
        outside.mkdir()
        if os.name == "nt":
            subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", str(path), str(outside)],
                check=True,
                capture_output=True,
                timeout=10,
            )
        else:
            path.symlink_to(outside, target_is_directory=True)
    else:
        original = tmp_path / "original.py"
        original.write_bytes(MOVED)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        os.link(original, path)
    # Call the filesystem validation even if Git independently notices an untracked link.
    with pytest.raises(helper.Refused, match="plain, unlinked"):
        helper.render(
            repo,
            {
                "branch": BRANCH,
                "moves": [
                    {"source": SOURCE, "target": TARGET, "replace": linked == TARGET},
                ],
            },
        )


def test_existing_target_needs_replace_and_gate_lists_each_path(repo, capsys):
    second_source = "checks/proposed/step5/test_second.py"
    second_target = "checks/locked/step5/test_second.py"
    put(repo, TARGET, b"def test_old():\n    assert False\n")
    git(repo, "update-ref", BASE, commit(repo, "existing locked file"))
    put(repo, second_source, MOVED)
    commit(repo, "second check")
    assert prepare(repo) == 1
    assert "Replacement marker does not match the target." in capsys.readouterr().err
    ident, lines = pending(repo, capsys, (SOURCE, TARGET, True), (second_source, second_target, False))
    assert lines[:2] == [f"git mv -f {SOURCE} {TARGET}", f"git mv {second_source} {second_target}"]
    assert json.loads(lines[2].split(": ", 1)[1])[-3:] == ["--allow-locked", TARGET, second_target]
    assert approve(repo, ident) == 0
    move(repo, replace=True)
    move(repo, second_source, second_target)
    commit(repo, "lock two checks")
    assert action(repo, ident, "bind") == 0
    assert (repo / TARGET).read_bytes() == MOVED


def test_identical_replacement_cannot_produce_a_locked_diff(repo, capsys):
    put(repo, TARGET, MOVED)
    git(repo, "update-ref", BASE, commit(repo, "existing locked file"))
    assert prepare(repo, (SOURCE, TARGET, True)) == 1
    assert capsys.readouterr().err.strip() == "Replacement would leave the locked file unchanged."
    assert not (repo / "runs").exists()


@pytest.mark.parametrize(("quote", "expected"), [("", 1), (" \n ", 1), ("é" * 512, 0), ("é" * 512 + "a", 1)])
def test_quote_boundary(repo, capsys, monkeypatch, quote, expected):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    assert approve(repo, ident, quote) == expected
    assert record(repo, ident)["quote"] == (None if expected else quote)


@pytest.mark.parametrize("stage", ["prepare", "approve", "bind"])
def test_stale_head_and_reuse_refuse_without_gate(repo, capsys, monkeypatch, stage):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    if stage != "prepare":
        assert approve(repo, ident) == 0
    if stage == "bind":
        move(repo)
        head = commit(repo, "approved move")
        assert action(repo, ident, "bind") == 0
        git(repo, "commit", "--amend", "-qm", "different commit with the same moves")
        assert git(repo, "rev-parse", "HEAD") != head
        assert git(repo, "diff", "--name-only", head, "HEAD") == ""
    else:
        git(repo, "commit", "--allow-empty", "-qm", "unapproved head")
    monkeypatch.setattr(helper, "run_quiet", lambda *_, **__: pytest.fail("stale approval reached gate"))
    if stage == "prepare":
        assert approve(repo, ident) == 1
        assert record(repo, ident)["status"] == "pending"
    elif stage == "approve":
        move(repo)
        commit(repo, "moves after the branch advanced")
        assert action(repo, ident, "bind") == 1
        assert record(repo, ident)["candidate"] is None
    else:
        assert action(repo, ident, "bind") == action(repo, ident, "execute") == 1
        assert record(repo, ident)["candidate"] == head


def test_head_moves_during_prepare(repo, capsys, monkeypatch):
    def rehearse(root, _):
        git(root, "commit", "--allow-empty", "-qm", "concurrent commit")

    monkeypatch.setattr(helper, "rehearse", rehearse)
    assert prepare(repo) == 1
    assert capsys.readouterr().err.strip() == "Reviewed branch changed."
    assert not (repo / "runs").exists()


@pytest.mark.parametrize("variant", ["extra locked", "missing locked", "other edit", "altered blob"])
def test_candidate_must_match_exact_moves(repo, capsys, monkeypatch, variant):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    assert approve(repo, ident) == 0
    if variant != "missing locked":
        move(repo)
    if variant == "altered blob":
        put(repo, TARGET, MOVED + b"# changed\n")
    elif variant == "extra locked":
        put(repo, OTHER, b"")
    else:
        put(repo, "other.txt", b"related change\n")
    commit(repo, "candidate")
    assert action(repo, ident, "bind") == 1
    assert record(repo, ident)["candidate"] is None
    assert "Candidate " in capsys.readouterr().err


@pytest.mark.parametrize("failure", ["test", "lesson"])
def test_rehearsal_failure_leaves_no_record(repo, capsys, failure):
    if failure == "test":
        put(repo, SOURCE, b"def test_fails():\n    assert False\n")
    else:
        (repo / "docs/LESSONS.md").unlink()
    commit(repo, "rehearsal will fail")
    assert prepare(repo) == 1
    assert not (repo / "runs").exists()
    assert (
        capsys.readouterr().err.strip()
        == {
            "test": "Moved tests failed in rehearsal.",
            "lesson": "Lesson evidence failed in rehearsal.",
        }[failure]
    )


def test_scripts_checked_again_before_execution(repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    assert approve(repo, ident) == 0
    move(repo)
    commit(repo, "lock")
    assert action(repo, ident, "bind") == 0
    script = "scripts/session_host.py"
    put(repo, script, b"raise AssertionError('untrusted')\n")
    git(repo, "update-index", "--assume-unchanged", script)
    monkeypatch.setattr(helper, "run_quiet", lambda *_, **__: pytest.fail("changed script reached gate"))
    assert action(repo, ident, "execute") == 1
    assert capsys.readouterr().err.strip() == "Trusted scripts differ from the canonical base."


def test_missing_record_and_extra_flags(repo, capsys):
    ident = "a" * 32
    assert action(repo, ident, "execute") == 1
    assert capsys.readouterr().err.strip() == "Approval record is missing."
    for flags in (["--full"], ["--allow-locked", TARGET], ["--id", ident], ["--branch", BRANCH]):
        with pytest.raises(SystemExit) as exc:
            helper.main(["execute", "--id", ident, *flags], root=repo)
        assert exc.value.code == 2
        assert capsys.readouterr().err.strip() == "Invalid approved gate arguments."
    assert not (repo / "runs").exists()


def test_help_creates_no_records(repo, capsys):
    with pytest.raises(SystemExit) as exc:
        helper.main(["--help"], root=repo)
    assert exc.value.code == 0
    assert "prepare,approve,bind,execute" in capsys.readouterr().out
    assert not (repo / "runs").exists()


def test_render_boundary(repo, monkeypatch):
    approval = {"branch": BRANCH, "moves": [{"source": SOURCE, "target": TARGET, "replace": False}]}
    monkeypatch.setattr(sys, "executable", "python")
    padding = 8000 - len(helper.render(repo, approval))
    monkeypatch.setattr(sys, "executable", "python" + "x" * padding)
    assert len(helper.render(repo, approval)) == 8000
    monkeypatch.setattr(sys, "executable", "python" + "x" * (padding + 1))
    with pytest.raises(helper.Refused, match="Rendered approval is too large"):
        helper.render(repo, approval)


@pytest.mark.parametrize("size", [16385, 16386])
def test_record_read_boundary(repo, capsys, monkeypatch, size):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    name = f"runs/approved-gate/{ident}.json"
    original = (repo / name).read_bytes()
    put(repo, name, original.ljust(size))
    if size == 16385:
        assert approve(repo, ident) == 0
        assert record(repo, ident)["status"] == "approved"
    else:
        assert approve(repo, ident) == 1
        assert capsys.readouterr().err.strip() == "Approval record is too large."


@pytest.mark.parametrize("race", ["clone head", "main head", "base"])
def test_gate_fetch_race_is_refused_before_receipt(repo, monkeypatch, capsys, race):
    expected_base, expected_head = "a" * 40, "b" * 40
    fetched = "c" * 40 if race == "clone head" else expected_head
    main_tip = "e" * 40 if race == "main head" else expected_head
    checked_base = "d" * 40 if race == "base" else expected_base
    monkeypatch.setenv("ARGUSWATCH_APPROVED_GATE", f"{expected_base}:{expected_head}")
    monkeypatch.setattr(session_checks, "fetch", lambda *_: fetched)
    monkeypatch.setattr(session_checks, "checked_base", lambda *_: checked_base)

    def unexpected(*_, **__):
        pytest.fail("stale fetched head reached gate")

    def run(command, **_):
        assert command == ["git", "rev-parse", "--verify", "refs/heads/" + BRANCH]
        return SimpleNamespace(stdout=main_tip + "\n")

    monkeypatch.setattr(session_checks, "gate", unexpected)
    receipt = repo / "runs/host" / fetched / "full_gate.json"
    put(repo, str(receipt.relative_to(repo)), b"previous evidence")
    assert (
        session_checks.main(
            ["gate", "--branch", BRANCH, "--full", "--allow-locked", TARGET],
            repo,
            repo,
            lambda _: None,
            runner=run,
        )
        == 1
    )
    assert receipt.read_bytes() == b"previous evidence"
    assert capsys.readouterr().err.strip() == "Approved gate base or head changed."
