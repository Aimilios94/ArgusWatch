"""Approval lifecycle tests with disposable Git repositories and a fake full gate."""

import json
import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]
BRANCH = "feat/approved-lock"
BASE = "refs/remotes/github/master"
SOURCE = "checks/proposed/step5/test_move.py"
TARGET = "checks/locked/step5/test_move.py"
OTHER = "checks/locked/step5/test_other.py"
MOVED = b"from pathlib import Path\n\ndef test_location():\n    assert Path(__file__).parts[-3] == 'locked'\n"


def import_helper():
    from scripts import approved_gate

    return approved_gate


@pytest.fixture
def helper():
    return import_helper()


def test_import_does_not_run_cli_or_disable_bytecode(tmp_path):
    env = dict(os.environ, PYTHONPYCACHEPREFIX=str(tmp_path / "pycache"))
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; from scripts import approved_gate; assert sys.dont_write_bytecode is False",
        ],
        cwd=ROOT,
        env=env,
        check=False,
        capture_output=True,
        timeout=30,
    )
    assert (result.returncode, result.stdout, result.stderr) == (0, b"", b"")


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
def repo(helper, tmp_path):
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
    helper = import_helper()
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
    helper = import_helper()
    return helper.main(["approve", "--id", ident, "--quote", quote], root=root)


def action(root, ident, name):
    helper = import_helper()
    return helper.main([name, "--id", ident], root=root)


def move(root, source=SOURCE, target=TARGET, replace=False):
    (root / target).parent.mkdir(parents=True, exist_ok=True)
    git(root, "mv", *(["-f"] if replace else []), source, target)


def fast_rehearsal(monkeypatch):
    helper = import_helper()
    monkeypatch.setattr(helper, "rehearse", lambda *_: None)


def test_lifecycle_rehearses_in_locked_copy_and_executes_rendered_argv(helper, repo, capsys, monkeypatch):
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
    assert capsys.readouterr().out == "Approval recorded.\n"
    assert record(repo, ident)["quote"] == quote
    assert record(repo, ident)["status"] == "approved"
    assert approve(repo, ident, "different text") == 1
    assert record(repo, ident)["quote"] == quote
    assert action(repo, ident, "execute") == 1
    assert calls == []
    move(repo)
    head = commit(repo, "lock check")
    assert action(repo, ident, "bind") == 0
    assert capsys.readouterr().out == "Candidate bound.\n"
    assert record(repo, ident)["candidate"] == head
    assert action(repo, ident, "execute") == 0
    [(command, options)] = calls
    assert command == argv
    assert options["cwd"] == repo
    assert options["shell"] is False
    assert options["stdin"] == options["stdout"] == options["stderr"] == subprocess.DEVNULL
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
def test_invalid_move_never_rehearses(helper, repo, monkeypatch, source, target, replace):
    put(repo, "checks/locked/step5/.keep", b"")
    commit(repo, "make destination directory")
    git(repo, "update-ref", BASE, "HEAD")
    monkeypatch.setattr(helper, "rehearse", lambda *_: pytest.fail("invalid move reached rehearsal"))
    assert prepare(repo, (source, target, replace)) == 1
    assert not (repo / "runs").exists()
    assert (repo / SOURCE).read_bytes() == MOVED


@pytest.mark.parametrize("linked", [SOURCE, TARGET, "checks/locked/step5"])
def test_hardlinked_file_or_linked_parent_refused(helper, repo, tmp_path, linked):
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
def test_stale_head_and_reuse_refuse_without_gate(helper, repo, capsys, monkeypatch, stage):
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


def test_head_moves_during_prepare(helper, repo, capsys, monkeypatch):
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


def test_scripts_checked_again_before_execution(helper, repo, capsys, monkeypatch):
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


def test_missing_record_and_extra_flags(helper, repo, capsys):
    ident = "a" * 32
    assert action(repo, ident, "execute") == 1
    assert capsys.readouterr().err.strip() == "Approval record is missing."
    for flags in (["--full"], ["--allow-locked", TARGET], ["--id", ident], ["--branch", BRANCH]):
        with pytest.raises(SystemExit) as exc:
            helper.main(["execute", "--id", ident, *flags], root=repo)
        assert exc.value.code == 2
        assert capsys.readouterr().err.strip() == "Invalid approved gate arguments."
    assert not (repo / "runs").exists()


def test_help_creates_no_records(helper, repo, capsys):
    with pytest.raises(SystemExit) as exc:
        helper.main(["--help"], root=repo)
    assert exc.value.code == 0
    assert "prepare,approve,bind,execute" in capsys.readouterr().out
    assert not (repo / "runs").exists()


def test_render_boundary(helper, repo, monkeypatch):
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


@pytest.mark.parametrize("changed_ref", ["head", "base"])
def test_ref_change_during_gate_setup_is_refused(helper, repo, capsys, monkeypatch, changed_ref):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    assert approve(repo, ident) == 0
    move(repo)
    head = commit(repo, "lock check")
    assert action(repo, ident, "bind") == 0
    bound = record(repo, ident)
    assert bound["candidate"] == head

    host_env = helper.host_env

    def change_ref():
        env = host_env()
        if changed_ref == "head":
            git(repo, "commit", "--allow-empty", "-qm", "concurrent commit")
        else:
            git(repo, "update-ref", BASE, "HEAD^")
        return env

    monkeypatch.setattr(helper, "host_env", change_ref)
    monkeypatch.setattr(helper, "run_quiet", lambda *_, **__: pytest.fail("stale approval reached gate"))
    assert action(repo, ident, "execute") == 1
    assert capsys.readouterr().err.strip() == "Candidate branch changed."
    assert record(repo, ident) == bound


def assert_diagnostic(capsys, message):
    assert capsys.readouterr() == ("", message + "\n")


def unexpected_rehearsal(*_):
    pytest.fail("unexpected rehearsal")


def unexpected_gate(*_, **__):
    pytest.fail("unexpected full gate")


def approval_path(repo, ident):
    return repo / "runs/approved-gate" / f"{ident}.json"


def ordinary_move():
    return {"source": SOURCE, "target": TARGET, "replace": False}


@pytest.mark.parametrize(("name", "allowed"), [(".env.example", True), (".env.audit-fixture", False)])
def test_tracked_environment_paths(helper, repo, capsys, monkeypatch, name, allowed):
    put(repo, name, b"DEMO=placeholder\n")
    git(repo, "add", "-f", "--", name)
    commit(repo, "add synthetic environment file", stage=False)
    if allowed:
        fast_rehearsal(monkeypatch)
        ident, _ = pending(repo, capsys)
        assert record(repo, ident)["status"] == "pending"
    else:
        monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
        assert prepare(repo) == 1
        assert_diagnostic(capsys, "Unsupported tracked path.")
        assert not (repo / "runs").exists()


@pytest.mark.parametrize(
    ("platform", "is_main", "in_root", "expected"),
    [
        ("nt", True, True, 0),
        ("nt", False, True, 1),
        ("posix", False, True, 0),
        ("posix", False, False, 1),
    ],
)
def test_cli_default_root(helper, repo, capsys, monkeypatch, platform, is_main, in_root, expected):
    fast_rehearsal(monkeypatch)
    monkeypatch.setattr(helper, "ROOT", repo)
    monkeypatch.setattr(helper.github_base, "MAIN", repo if is_main else repo.parent)
    monkeypatch.setattr(helper, "os", SimpleNamespace(**(vars(os) | {"name": platform})))
    monkeypatch.chdir(repo if in_root else repo.parent)
    assert helper.main(["prepare", "--branch", BRANCH, "--move", f"{SOURCE}:{TARGET}"]) == expected
    if expected:
        assert_diagnostic(capsys, "Run the helper from trusted main.")
        assert not (repo / "runs").exists()
    else:
        assert capsys.readouterr().out.startswith("Pending approval ")


def test_cli_subdirectory_is_not_checkout_root(helper, repo, capsys, monkeypatch):
    subdirectory = repo / "empty"
    subdirectory.mkdir()
    monkeypatch.setattr(helper, "prepare", lambda *_: pytest.fail("subdirectory reached prepare"))
    assert prepare(subdirectory) == 1
    assert_diagnostic(capsys, "Run the helper from trusted main.")
    assert not (repo / "runs").exists()


def test_plain_missing_path(helper, repo):
    path = "checks/proposed/step5/nonexistent.py"
    assert helper.plain(repo, path, required=False) is None
    with pytest.raises(helper.Refused) as exc:
        helper.plain(repo, path)
    assert str(exc.value) == "Required path is missing."


@pytest.mark.parametrize(
    "path",
    [
        "checks/proposed/step5//test_move.py",
        "others/proposed/step5/test_move.py",
        "checks/proposed/step5/test_move.py.",
        "checks/proposed/step5/.gitkeep",
        "checks/proposed/step5/.ENV.audit-fixture",
    ],
)
def test_move_path_components(helper, path):
    assert helper.valid_path(SOURCE, "checks/proposed/") is True
    assert helper.valid_path(path, "checks/proposed/") is False


@pytest.mark.parametrize("moves", [[], {}])
def test_move_list_must_be_nonempty(helper, moves):
    with pytest.raises(helper.Refused) as exc:
        helper.validate_moves(moves)
    assert str(exc.value) == "At least one move is required."


def test_move_rejects_extra_key(helper):
    with pytest.raises(helper.Refused) as exc:
        helper.validate_moves([ordinary_move() | {"extra": True}])
    assert str(exc.value) == "Invalid move."


@pytest.mark.parametrize(
    ("source", "target"),
    [
        (SOURCE, OTHER),
        ("checks/proposed/step5/Makefile", "checks/locked/step5/Makefile"),
    ],
)
def test_replacement_name_must_match_and_have_extension(helper, source, target):
    helper.validate_moves([ordinary_move() | {"replace": True}])
    with pytest.raises(helper.Refused) as exc:
        helper.validate_moves([{"source": source, "target": target, "replace": True}])
    assert str(exc.value) == "Replacement must keep the same relative file name."


def test_move_targets_are_unique_ignoring_case(helper):
    second = {
        "source": "checks/proposed/step5/test_second.py",
        "target": "checks/locked/step5/Test_Move.py",
        "replace": False,
    }
    with pytest.raises(helper.Refused) as exc:
        helper.validate_moves([ordinary_move(), second])
    assert str(exc.value) == "Duplicate move path."


@pytest.mark.parametrize(
    ("current_branch", "requested_branch", "error"),
    [
        ("fix/invalid-prefix", "fix/invalid-prefix", "Invalid branch."),
        ("feat/other", BRANCH, "Check out the requested branch in trusted main."),
    ],
)
def test_prepare_refuses_wrong_branch(helper, repo, capsys, monkeypatch, current_branch, requested_branch, error):
    git(repo, "switch", "-qc", current_branch)
    monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
    argv = ["prepare", "--branch", requested_branch, "--move", f"{SOURCE}:{TARGET}"]
    assert helper.main(argv, root=repo) == 1
    assert_diagnostic(capsys, error)
    assert not (repo / "runs").exists()


def test_prepare_requires_clean_checkout(helper, repo, capsys, monkeypatch):
    put(repo, "dirty.txt", b"untracked\n")
    monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Trusted main must be clean.")
    assert not (repo / "runs").exists()


def test_prepare_requires_canonical_ancestor(repo, capsys, monkeypatch):
    unrelated = git(repo, "commit-tree", "HEAD^{tree}", "-m", "unrelated")
    git(repo, "update-ref", BASE, unrelated)
    fast_rehearsal(monkeypatch)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Approved gate checks unavailable.")
    assert not (repo / "runs").exists()


def test_prepare_checks_entire_tree_before_clone(helper, repo, capsys, monkeypatch):
    # A Git symlink entry works even on Windows hosts without filesystem symlink rights.
    git(repo, "config", "core.symlinks", "false")
    put(repo, "sample-link", b"sample-target")
    blob = git(repo, "hash-object", "-w", "sample-link")
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob},sample-link")
    commit(repo, "add symlink entry outside move paths", stage=False)
    assert git(repo, "status", "--short") == ""
    real_git = helper.git

    def before_clone(root, *args, **kwargs):
        assert args[0] != "clone", "unsupported tree reached clone"
        return real_git(root, *args, **kwargs)

    monkeypatch.setattr(helper, "git", before_clone)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Unsupported rehearsal tree.")
    assert not (repo / "runs").exists()


def test_record_write_boundary(helper, tmp_path):
    path = tmp_path / "approval.json"
    helper.save(path, {"x": "a" * 16375})
    original = path.read_bytes()
    assert len(original) == 16385
    assert original.endswith(b"\n")
    assert json.loads(original) == {"x": "a" * 16375}

    for destination in (path, tmp_path / "new.json"):
        with pytest.raises(helper.Refused) as exc:
            helper.save(destination, {"x": "a" * 16376})
        assert str(exc.value) == "Approval record is too large."
    assert path.read_bytes() == original
    assert not (tmp_path / "new.json").exists()


def test_prepare_refuses_reviewed_locked_changes(helper, repo, capsys, monkeypatch):
    put(repo, OTHER, b"# already locked on the feature branch\n")
    commit(repo, "edit unrelated locked test")
    monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Reviewed head already changes locked paths.")
    assert not (repo / "runs").exists()


@pytest.mark.parametrize(
    ("path", "replace", "error"),
    [
        (SOURCE, False, "Move source must be a committed regular file."),
        (TARGET, True, "Replacement target must be a committed regular file."),
    ],
)
def test_prepare_checks_committed_move_paths(helper, repo, capsys, monkeypatch, path, replace, error):
    if path == SOURCE:
        git(repo, "rm", "--cached", "--", SOURCE)
    else:
        put(repo, TARGET, b"# ignored target\n")
    put(repo, ".gitignore", f"/runs/\n/{path}\n".encode())
    commit(repo, "ignore fixture move path")
    assert (repo / path).is_file()
    assert git(repo, "status", "--short") == ""
    monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
    assert prepare(repo, (SOURCE, TARGET, replace)) == 1
    assert_diagnostic(capsys, error)
    assert not (repo / "runs").exists()


def test_prepare_checks_committed_target_even_when_absent_on_disk(helper, repo, capsys, monkeypatch):
    put(repo, TARGET, b"# existing locked file\n")
    git(repo, "update-ref", BASE, commit(repo, "add locked target to base"))
    git(repo, "update-index", "--skip-worktree", TARGET)
    (repo / TARGET).unlink()
    assert git(repo, "status", "--short") == ""
    monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Move target already exists in the reviewed commit.")
    assert not (repo / "runs").exists()


def test_invalid_approval_id(repo, capsys):
    assert action(repo, "a" * 33, "execute") == 1
    assert_diagnostic(capsys, "Invalid approval ID.")
    assert not (repo / "runs").exists()


def test_exact_move_cannot_bind_without_approval(repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    move(repo)
    commit(repo, "move before approval")
    assert action(repo, ident, "bind") == 1
    assert_diagnostic(capsys, "Approval is pending.")
    saved = record(repo, ident)
    assert saved["status"] == "pending"
    assert saved["candidate"] is None


def test_approval_refuses_changed_base(repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    git(repo, "update-ref", BASE, "HEAD")
    assert approve(repo, ident) == 1
    assert_diagnostic(capsys, "Approval base changed.")
    saved = record(repo, ident)
    assert saved["status"] == "pending"
    assert saved["quote"] is None


def test_gate_failure_preserves_bound_record(helper, repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    assert approve(repo, ident) == 0
    move(repo)
    commit(repo, "lock check")
    assert action(repo, ident, "bind") == 0
    capsys.readouterr()
    path = approval_path(repo, ident)
    bound = path.read_bytes()
    calls = []

    def fail_gate(argv, root, **kwargs):
        calls.append((argv, root))
        return 7

    monkeypatch.setattr(helper, "run_quiet", fail_gate)
    assert action(repo, ident, "execute") == 1
    assert_diagnostic(capsys, "Approved full gate failed. See the host gate reports.")
    [(_, gate_root)] = calls
    assert gate_root == repo
    assert path.read_bytes() == bound


@pytest.mark.parametrize(
    ("updates", "command", "error"),
    [
        ({"extra": True}, "approve", "Invalid approval record."),
        ({"status": "revoked", "quote": "Yes"}, "execute", "Invalid approval record."),
        ({"moves": []}, "approve", "At least one move is required."),
    ],
)
def test_malformed_record_refused_before_lock(repo, capsys, monkeypatch, updates, command, error):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    invalid = record(repo, ident) | updates
    path = approval_path(repo, ident)
    path.write_bytes(json.dumps(invalid).encode("utf-8") + b"\n")
    if command == "approve":
        assert approve(repo, ident) == 1
    else:
        assert action(repo, ident, command) == 1
    assert_diagnostic(capsys, error)
    assert not path.with_suffix(".lock").exists()
    assert record(repo, ident) == invalid


def test_record_id_must_match_filename(repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    second = "a" * 32 if ident != "a" * 32 else "b" * 32
    path = approval_path(repo, second)
    path.write_bytes(approval_path(repo, ident).read_bytes())
    assert approve(repo, second) == 1
    assert_diagnostic(capsys, "Invalid approval record.")
    assert not path.with_suffix(".lock").exists()
    assert record(repo, ident)["status"] == "pending"


def test_approval_rereads_record_after_lock(helper, repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    real_lock = helper.record_lock
    first = record(repo, ident) | {"status": "approved", "quote": "First approval"}

    @contextmanager
    def lock_after_first_approval(root, record_id):
        with real_lock(root, record_id):
            approval_path(root, record_id).write_bytes(json.dumps(first).encode("utf-8") + b"\n")
            yield

    monkeypatch.setattr(helper, "record_lock", lock_after_first_approval)
    assert approve(repo, ident, "Second approval") == 1
    assert_diagnostic(capsys, "Approval has already been recorded.")
    assert record(repo, ident) == first


def test_approval_store_must_be_ignored(repo, tmp_path, capsys, monkeypatch):
    put(repo, ".gitignore", b"# runs are not ignored\n")
    put(repo, ".git/info/exclude", b"")
    excludes = tmp_path / "empty-excludes"
    excludes.write_bytes(b"")
    git(repo, "config", "core.excludesFile", str(excludes))
    commit(repo, "remove runs ignore rule")
    fast_rehearsal(monkeypatch)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Approved gate checks unavailable.")
    assert not (repo / "runs").exists()


def change_host_script(repo, *, assume_unchanged):
    script = "scripts/session_host.py"
    put(repo, script, b"# changed fixture host script\n")
    if assume_unchanged:
        git(repo, "update-index", "--assume-unchanged", script)
    else:
        commit(repo, "change host script")
    assert git(repo, "status", "--short") == ""


def test_prepare_checks_trusted_scripts_before_rehearsal(helper, repo, capsys, monkeypatch):
    change_host_script(repo, assume_unchanged=False)
    monkeypatch.setattr(helper, "rehearse", unexpected_rehearsal)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, "Trusted scripts differ from the canonical base.")
    assert not (repo / "runs").exists()


@pytest.mark.parametrize(
    ("changed", "error"),
    [
        ("base", "Reviewed branch changed."),
        ("branch", "Check out the requested branch in trusted main."),
        ("render", "Reviewed branch changed."),
        ("scripts", "Trusted scripts differ from the canonical base."),
    ],
)
def test_prepare_rechecks_after_rehearsal(helper, repo, capsys, monkeypatch, changed, error):
    reviewed = git(repo, "rev-parse", "HEAD")
    base = git(repo, "rev-parse", BASE)

    def rehearse(root, _):
        if changed == "base":
            git(root, "update-ref", BASE, reviewed)
        elif changed == "branch":
            git(root, "switch", "-qc", "feat/other")
        elif changed == "render":
            (root / TARGET).parent.mkdir()
        else:
            change_host_script(root, assume_unchanged=True)
        assert git(root, "status", "--short") == ""
        assert git(root, "rev-parse", "HEAD") == git(root, "rev-parse", f"refs/heads/{BRANCH}") == reviewed
        assert git(root, "rev-parse", BASE) == (reviewed if changed == "base" else base)

    monkeypatch.setattr(helper, "rehearse", rehearse)
    assert prepare(repo) == 1
    assert_diagnostic(capsys, error)
    assert not (repo / "runs").exists()


def test_candidate_checks_locked_scope_against_base(helper, repo):
    base = git(repo, "rev-parse", BASE)
    put(repo, OTHER, b"# unrelated locked change\n")
    reviewed = commit(repo, "add unrelated locked test")
    move(repo)
    head = commit(repo, "apply only the listed move")
    approval = {"base": base, "reviewed_head": reviewed, "moves": [ordinary_move()]}
    with pytest.raises(helper.Refused) as exc:
        helper.verify_candidate(repo, approval, head)
    assert str(exc.value) == "Candidate changes differ from the approved moves."


def test_approve_rechecks_trusted_scripts(repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    change_host_script(repo, assume_unchanged=True)
    assert approve(repo, ident) == 1
    assert_diagnostic(capsys, "Trusted scripts differ from the canonical base.")
    saved = record(repo, ident)
    assert saved["status"] == "pending"
    assert saved["quote"] is None


@pytest.mark.parametrize(
    ("changed", "error"),
    [
        ("scripts", "Trusted scripts differ from the canonical base."),
        ("branch", "Check out the requested branch in trusted main."),
    ],
)
def test_execute_rechecks_scripts_and_branch_after_environment_setup(helper, repo, capsys, monkeypatch, changed, error):
    fast_rehearsal(monkeypatch)
    ident, _ = pending(repo, capsys)
    assert approve(repo, ident) == 0
    move(repo)
    head = commit(repo, "lock check")
    assert action(repo, ident, "bind") == 0
    capsys.readouterr()
    path = approval_path(repo, ident)
    bound = path.read_bytes()
    host_env = helper.host_env

    def change_during_setup():
        env = host_env()
        if changed == "scripts":
            change_host_script(repo, assume_unchanged=True)
        else:
            git(repo, "switch", "-qc", "feat/other")
            assert git(repo, "rev-parse", "HEAD") == git(repo, "rev-parse", f"refs/heads/{BRANCH}") == head
        return env

    monkeypatch.setattr(helper, "host_env", change_during_setup)
    monkeypatch.setattr(helper, "run_quiet", unexpected_gate)
    assert action(repo, ident, "execute") == 1
    assert_diagnostic(capsys, error)
    assert path.read_bytes() == bound


def test_prepare_keeps_separate_pending_records(helper, repo, capsys, monkeypatch):
    fast_rehearsal(monkeypatch)
    ids = iter(("a" * 32, "b" * 32))
    monkeypatch.setattr(helper, "uuid4", lambda: SimpleNamespace(hex=next(ids)))

    first, _ = pending(repo, capsys)
    assert first == "a" * 32
    first_path = approval_path(repo, first)
    first_bytes = first_path.read_bytes()
    second, _ = pending(repo, capsys)
    assert second == "b" * 32
    assert record(repo, second)["status"] == "pending"
    assert first_path.read_bytes() == first_bytes
