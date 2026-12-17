"""PLAN 52 scope and PLAN 54 reuse through the Git and receipt boundaries."""

import json
import subprocess
from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

import pytest

from scripts import approved_gate, gate, publish_pr, session_checks, session_tasks
from scripts.session_host import check_clone

ROOT = Path(__file__).resolve().parents[3]
BASE = "refs/remotes/github/master"
BRANCH = "feat/lock"
SOURCE = "checks/proposed/gate/test_example.py"
TARGET = "checks/locked/gate/test_example.py"
SECOND = "checks/locked/gate/test_second.py"
PASS = "GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok"
LOCATION = "scripts/example.py:10"
BODY = b"def test_example():\n    assert True\n"
FULL = ("--full", "--allow-locked", TARGET)
REVIEW_REQUIRED = "Full gate requires a clean review of this commit."
PYTEST_PASS = "example.py::test_pass PASSED [100%]\n================ 1 passed in 0.01s ================\n"


def git(root, *args):
    return (
        subprocess.run(["git", "-C", str(root), *map(str, args)], check=True, capture_output=True, timeout=30)
        .stdout.decode("utf-8")
        .strip()
    )


def put(root, path, body):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(body)


def commit(root, subject):
    git(root, "add", "-A")
    git(root, "commit", "-qm", subject)
    return git(root, "rev-parse", "HEAD")


def init(root):
    git(root, "config", "user.name", "Fixture")
    git(root, "config", "user.email", "fixture@example.test")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "commit.gpgsign", "false")


def receipt(root, head, name, data):
    put(root, f"runs/host/{head}/{name}.json", json.dumps(data).encode())


def read(root, head, name):
    return json.loads((root / "runs/host" / head / f"{name}.json").read_bytes())


@pytest.fixture
def repo(tmp_path):
    root, clone, checkout, origin = (tmp_path / name for name in ("main", "clone", "gate", "origin.git"))
    git(tmp_path, "init", "-qb", "feat/main", root)
    init(root)
    put(root, ".gitignore", b"/runs/\n/.venv-linux/\n")
    put(root, "docs/STATUS.md", b"# old status\n")
    put(root, "app.py", BODY)
    put(root, SECOND, b"# existing check\n")
    base = commit(root, "base")
    git(root, "update-ref", BASE, base)
    git(tmp_path, "clone", "-q", "--local", "-c", "core.autocrlf=false", root, clone)
    init(clone)
    git(clone, "switch", "-q", "-c", BRANCH)
    git(clone, "remote", "remove", "origin")
    git(clone, "update-ref", BASE, base)
    git(tmp_path, "init", "-q", "--bare", origin)
    git(root, "remote", "add", "github", origin)
    git(root, "push", "-q", "github", "HEAD:refs/heads/master")
    gate_calls = []
    gate_errors = []
    pr_bodies = []

    def runner(command, *, check, **kwargs):
        if command[:3] == ["git", "remote", "get-url"]:
            return subprocess.CompletedProcess(command, 0, "git@github.com:owner/repo.git\n", "")
        if command[:3] == ["gh", "pr", "list"]:
            return subprocess.CompletedProcess(command, 0, "[]", "")
        if command[:3] == ["gh", "pr", "create"]:
            pr_bodies.append(kwargs["input"])
            return subprocess.CompletedProcess(command, 0, "https://github.com/owner/repo/pull/42\n", "")
        if command[0] == "git":
            return subprocess.run(command, check=check, **kwargs)
        gate_calls.append(command)
        if command[0] == "docker":
            (checkout / ".venv-linux/bin").mkdir(parents=True, exist_ok=True)
            return subprocess.CompletedProcess(command, 0, "", "")
        assert Path(command[1]).name == "gate.py"
        if gate_errors:
            raise gate_errors.pop(0)
        args = command[2:]
        if "--internal-core-run" in args:
            invocation = args[args.index("--internal-core-run") + 1]
            run = Path(args[args.index("--run") + 1])
            evidence = {
                "commit": git(checkout, "rev-parse", "HEAD"),
                "invocation": invocation,
                "core": core_pass(),
            }
            put(run, "core-result.json", json.dumps(evidence).encode())
        paths, _ = gate.changed_files(checkout, BASE, "--docs-only" in args)
        scope = args[args.index("--scope") + 1 : args.index("--allow-locked")] if "--scope" in args else []
        if gate.scope_violations(paths, scope, docs_only="--docs-only" in args):
            return subprocess.CompletedProcess(command, 1, "GATE FAIL scope=1\n", "")
        if gate.locked_violations(paths, args[args.index("--allow-locked") + 1 :]):
            return subprocess.CompletedProcess(command, 1, "GATE FAIL locked=1\n", "")
        return subprocess.CompletedProcess(command, 0, PASS + "\n", "")

    def invoke(*flags, core=False):
        return session_checks.main(
            ["gate", "--branch", BRANCH, *flags],
            root,
            clone,
            check_clone,
            checkout=checkout,
            runner=runner,
            require_core=core,
        )

    def publish(*allowed, preview=True):
        return publish_pr.main(
            ["--branch", BRANCH, *(["--print"] if preview else []), "--allow-locked", *allowed],
            root=root,
            clone=clone,
            runner=runner,
        )

    return SimpleNamespace(
        root=root,
        clone=clone,
        base=base,
        calls=gate_calls,
        gate_errors=gate_errors,
        invoke=invoke,
        publish=publish,
        checkout=checkout,
        pr_bodies=pr_bodies,
    )


@pytest.mark.parametrize(
    ("path", "allowed"),
    [
        ("docs/start.md", True),
        ("docs/staged/nested/PLAN.md", True),
        ("docs/learning-old/check.md", True),
        ("docs/prompts-old/check.md", True),
        ("docs/roadmap.json", True),
        ("docs/PLAN.md", False),
        ("docs/prompts/x.md", False),
        ("docs/prompts/nested/x.md", False),
        ("DECISIONS.md", False),
        ("docs/staged/x.py", False),
        ("docs/staged/x.json", False),
        ("docs/staged/roadmap.json", False),
        ("docs/ROADMAP.json", False),
        ("docs/file.MD", False),
        ("docs-old/x.md", False),
        ("DOCS/x.md", False),
        ("app.py", False),
    ],
)
def test_docs_only_scope_in_host_and_raw_gate(repo, capsys, monkeypatch, path, allowed):
    put(repo.clone, "scratch.tmp", b"[]\n")
    blob = git(repo.clone, "hash-object", "-w", "scratch.tmp")
    (repo.clone / "scratch.tmp").unlink()
    if path.startswith("DOCS/"):
        git(repo.clone, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
        git(repo.clone, "commit", "-qm", "documentation")
        head = git(repo.clone, "rev-parse", "HEAD")
    else:
        put(repo.clone, path, b"[]\n")
        head = commit(repo.clone, "documentation")
    assert repo.invoke("--full", "--docs-only", "--scope", "*") == int(not allowed)
    directory = repo.root / "runs/host" / head
    if allowed:
        assert read(repo.root, head, "full_gate") == {"commit": head, "line": PASS, "docs_only": True}
    else:
        assert repo.calls == []
        assert capsys.readouterr().out == f"GATE FAIL {head}\nDocs-only gate has out-of-scope changes.\n"
        assert not (directory / "full_gate.json").exists()

    monkeypatch.setattr(gate, "run_linux", lambda *_: (PYTEST_PASS, 0))
    monkeypatch.setattr(gate, "run_windows", lambda *_: (PYTEST_PASS, 0))
    monkeypatch.setattr(gate, "ruff", lambda *_: [])
    assert gate.main(["--checkout", str(repo.clone), "--docs-only", "--scope", "*"]) == int(not allowed)
    result = json.loads((repo.clone / "runs/gate/last.json").read_bytes())
    assert result["scope"] == ("ok" if allowed else "1")


@pytest.mark.parametrize(
    ("old", "new", "violations"),
    [
        ("docs/STATUS.md", "out.md", ["out.md"]),
        ("app.py", "docs/new.md", ["app.py"]),
        ("docs/STATUS.md", "docs/prompts/new.md", ["docs/prompts/new.md"]),
        ("docs/STATUS.md", "docs/new.md", []),
        ("app.py", None, ["app.py"]),
        ("docs/STATUS.md", None, []),
    ],
)
def test_docs_only_checks_both_rename_names_and_deletions(repo, old, new, violations, capsys):
    if new:
        (repo.clone / new).parent.mkdir(parents=True, exist_ok=True)
        git(repo.clone, "mv", old, new)
    else:
        git(repo.clone, "rm", "-q", old)
    expected = sorted([old, new] if new else [old])
    assert gate.changed_files(repo.clone, BASE, True) == (expected, True)
    head = commit(repo.clone, "move or delete")
    assert gate.changed_files(repo.clone, BASE, True) == (expected, False)
    assert gate.scope_violations(expected, ["*"], docs_only=True) == violations
    assert repo.invoke("--full", "--docs-only") == int(bool(violations))
    if violations:
        assert capsys.readouterr().out == f"GATE FAIL {head}\nDocs-only gate has out-of-scope changes.\n"


def test_docs_only_keeps_the_standard_scope_and_generated_path_rules_separate(repo):
    paths = ["app.py", "docs/new.md", "docs/PLAN.md"]
    assert gate.scope_violations(paths, []) == []
    assert gate.scope_violations(paths, ["docs/*"]) == ["app.py"]
    for path in (".venv/file", ".venv-linux/file", "runs/example.txt"):
        put(repo.clone, path, b"tracked here\n")
        git(repo.clone, "add", "-f", path)
    assert gate.changed_files(repo.clone, BASE) == ([], False)
    assert gate.changed_files(repo.clone, BASE, True) == (
        [".venv-linux/file", ".venv/file", "runs/example.txt"],
        True,
    )


def core_pass():
    return {
        "status": "PASS",
        "checked": 10,
        "stale": 0,
        "pending": 0,
        "digests": dict.fromkeys(session_checks.core_gate.OUTPUT_ROLES, "a" * 64),
    }


def proposed(repo, *, replace=False, accepted=False, source=SOURCE, target=TARGET, second=False):
    if replace:
        put(repo.clone, target, b"# superseded check\n")
        repo.base = commit(repo.clone, "old check")
        git(repo.root, "fetch", "-q", str(repo.clone), BRANCH)
        git(repo.root, "update-ref", BASE, repo.base)
        git(repo.root, "push", "-q", "github", repo.base + ":refs/heads/master")
        git(repo.clone, "update-ref", BASE, repo.base)
    put(repo.clone, source, BODY)
    if second:
        put(repo.clone, "checks/proposed/gate/second.py", b"# second check\n")
    parent = commit(repo.clone, "proposed")
    review = {
        "commit": parent,
        "completed": True,
        "clean": not accepted,
        "counts": {"high": 0, "medium": int(accepted), "low": 0},
        "findings": [{"severity": "medium", "location": LOCATION}] if accepted else [],
    }
    receipt(repo.root, parent, "review", review)
    return parent, review


def move(repo, source=SOURCE, target=TARGET):
    (repo.clone / target).parent.mkdir(parents=True, exist_ok=True)
    git(repo.clone, "mv", "-f", source, target)


@pytest.mark.parametrize("replace", [False, True], ids=["add", "replace"])
@pytest.mark.parametrize("accepted", [False, True], ids=["clean", "accepted"])
def test_lock_commit_runs_full_gate_even_with_passing_parent_receipt(repo, capsys, replace, accepted):
    parent, review = proposed(repo, replace=replace, accepted=accepted)
    opts = ("--accept-finding", LOCATION) if accepted else ()
    assert repo.invoke("--full", *opts, core=True) == 0
    assert len(repo.calls) == 2
    previous_gate = {"commit": parent, "line": PASS, "core": core_pass()}
    if accepted:
        previous_gate["accepted"] = [LOCATION]
    assert read(repo.root, parent, "full_gate") == previous_gate
    capsys.readouterr()

    move(repo)
    head = commit(repo.clone, "lock")
    if accepted:
        assert repo.invoke(*FULL) == 1
        assert len(repo.calls) == 2
        assert not (repo.root / "runs/host" / head / "full_gate.json").exists()
        capsys.readouterr()
    assert repo.invoke(*FULL, *opts, core=True) == 0
    assert len(repo.calls) == 4
    parent_command, lock_command = repo.calls[1::2]
    assert Path(lock_command[1]).name == "gate.py"
    assert "--linux-only" not in lock_command
    assert lock_command[lock_command.index("--allow-locked") + 1 :] == [TARGET]
    assert (
        parent_command[parent_command.index("--internal-core-run") + 1]
        != lock_command[lock_command.index("--internal-core-run") + 1]
    )
    assert read(repo.root, head, "review") == review | {"commit": head, "reused_from": parent}
    assert read(repo.root, head, "full_gate") == previous_gate | {"commit": head}
    summary = f"{PASS}\n{head}\n" + (f"accepted: {LOCATION}\n" if accepted else "")
    summary += "CORE PASS checked=10 stale=0 pending=0\n"
    assert (repo.root / "runs/host" / head / "summary.txt").read_text(encoding="utf-8") == summary
    assert (repo.clone / "runs/host" / f"{head}.txt").read_text(encoding="utf-8") == summary
    assert capsys.readouterr().out == summary
    assert session_tasks.branch_events(repo.root, repo.clone, BRANCH) == (True, not accepted)
    stop_gate = run_path(str(ROOT / ".claude/hooks/stop_gate.py"))
    for name in ("full_gate", "review"):
        receipt(repo.clone, head, name, read(repo.root, head, name))
    assert stop_gate["problems"](repo.clone) == []
    assert repo.publish(TARGET, preview=False) == 0
    counts = f"Review: high=0 medium={int(accepted)} low=0"
    assert repo.pr_bodies == [f"Commits\n- proposed\n- lock\n\n{counts}\n{PASS}"]

    # A previously copied review still needs the exact approval on retry.
    if accepted:
        assert repo.invoke("--full", *opts) == 1
        assert capsys.readouterr().out.endswith(
            "Full gate requires a completed review with findings for this commit.\n"
        )
    assert repo.invoke("--full") == 1
    assert capsys.readouterr().out.endswith(REVIEW_REQUIRED + "\n")
    assert not (repo.root / "runs/host" / head / "full_gate.json").exists()
    assert repo.invoke(*FULL, *opts) == 0


@pytest.mark.parametrize(
    "case",
    [
        "extra-file",
        "edited-byte",
        "merge",
        "wrong-source",
        "wrong-target",
        "source-retained",
        "source-modified",
        "extra-approval",
        "missing-approval",
        "too-few-targets",
        "mode-changed",
        "files-not-paired",
    ],
)
def test_non_lock_commit_still_requires_its_own_review(repo, capsys, case):
    source = "checks/proposed-old/gate/test_example.py" if case == "wrong-source" else SOURCE
    target = "checks/locked-old/gate/test_example.py" if case == "wrong-target" else TARGET
    proposed(repo, source=source, second=case in {"too-few-targets", "files-not-paired", "source-modified"})
    if case == "merge":
        git(repo.clone, "switch", "--detach", repo.base)
        put(repo.clone, "branch-only.md", b"# side\n")
        side = commit(repo.clone, "side")
        git(repo.clone, "switch", BRANCH)
        git(repo.clone, "merge", "--no-ff", "--no-commit", "-s", "ours", side)
    move(repo, source, target)
    if case in {"too-few-targets", "files-not-paired"}:
        move(repo, "checks/proposed/gate/second.py", SECOND)
        if case == "files-not-paired":
            put(repo.clone, SECOND, BODY)
    if case == "extra-file":
        put(repo.clone, "docs/extra.md", b"extra\n")
    if case == "edited-byte":
        put(repo.clone, target, BODY + b"\n")
    if case == "source-retained":
        put(repo.clone, source, BODY)
    if case == "source-modified":
        put(repo.clone, SECOND, b"# second check\n")
        put(repo.clone, "checks/proposed/gate/second.py", b"# changed in the lock commit\n")
    head = commit(repo.clone, "lock")
    if case == "mode-changed":
        git(repo.clone, "update-index", "--chmod=+x", TARGET)
        git(repo.clone, "commit", "--amend", "--no-edit", "-q")
        head = git(repo.clone, "rev-parse", "HEAD")

    flags = ["--full"]
    if case != "missing-approval":
        flags.extend(["--allow-locked", target])
    if case in {"extra-approval", "files-not-paired", "source-modified"}:
        flags.append(SECOND)
    assert repo.invoke(*flags) == 1
    assert repo.calls == []
    assert capsys.readouterr().out == f"GATE FAIL {head}\n{REVIEW_REQUIRED}\n"
    assert not (repo.root / "runs/host" / head / "review.json").exists()


@pytest.mark.parametrize(
    "problem", ["missing", "unclean", "other-commit", "incomplete", "legacy", "bad-counts", "non-bool"]
)
def test_invalid_parent_review_cannot_unlock_gate(repo, capsys, problem):
    parent, review = proposed(repo)
    if problem == "missing":
        (repo.root / "runs/host" / parent / "review.json").unlink()
    else:
        updates = {
            "unclean": {"clean": False},
            "other-commit": {"commit": repo.base},
            "incomplete": {"completed": False},
            "legacy": {},
            "bad-counts": {"counts": {"high": 0, "medium": 0, "low": False}},
            "non-bool": {"completed": 1},
        }
        if problem == "legacy":
            del review["completed"]
        receipt(repo.root, parent, "review", review | updates[problem])
    move(repo)
    head = commit(repo.clone, "lock")
    assert repo.invoke(*FULL) == 1
    assert capsys.readouterr().out == f"GATE FAIL {head}\n{REVIEW_REQUIRED}\n"
    assert repo.calls == []


def test_linked_parent_receipt_directory_cannot_authorize_reuse(repo, capsys):
    parent, _ = proposed(repo)
    directory = repo.root / "runs/host" / parent
    relocated = directory.rename(directory.with_suffix(".relocated"))
    try:
        directory.symlink_to(relocated, target_is_directory=True)
    except OSError:
        pytest.skip("directory symlinks unavailable")
    move(repo)
    head = commit(repo.clone, "lock")
    assert repo.invoke(*FULL) == 1
    assert capsys.readouterr().out == f"GATE FAIL {head}\n{REVIEW_REQUIRED}\n"
    assert repo.calls == []


def test_gate_timeout_after_review_reuse_can_be_retried(repo, capsys):
    parent, review = proposed(repo)
    move(repo)
    head = commit(repo.clone, "lock")
    repo.gate_errors.append(subprocess.TimeoutExpired("gate", timeout=1800, output="partial"))
    assert repo.invoke(*FULL) == 1
    assert "GATE FAIL (timed out after 30 min; the process tree was killed)" in capsys.readouterr().out
    assert read(repo.root, head, "review") == review | {"commit": head, "reused_from": parent}
    assert not (repo.root / "runs/host" / head / "full_gate.json").exists()
    assert repo.invoke(*FULL) == 0
    assert len(repo.calls) == 4
    assert read(repo.root, head, "full_gate") == {"commit": head, "line": PASS}


def test_parent_review_reused_with_named_finding(repo, capsys, monkeypatch):
    parent, review = proposed(repo, accepted=True)
    monkeypatch.setattr(approved_gate, "trusted_scripts", lambda *_: None)
    monkeypatch.setattr(approved_gate, "rehearse", lambda *_: None)

    def approval(*args):
        return approved_gate.main(args, root=repo.clone)

    assert approval("prepare", "--branch", BRANCH, "--move", f"{SOURCE}:{TARGET}", "--accept-finding", LOCATION) == 0
    pending, _, rendered = capsys.readouterr().out.splitlines()
    ident = pending.split()[-1]
    assert json.loads(rendered.removeprefix("Gate argv: "))[6:] == [
        "--full",
        f"--accept-finding={LOCATION}",
        "--allow-locked",
        TARGET,
    ]
    assert approval("approve", "--id", ident, "--quote", "Yes") == 0
    capsys.readouterr()
    move(repo)
    head = commit(repo.clone, "lock")
    assert repo.invoke(*FULL, "--accept-finding", "wrong.py:7") == 1
    assert capsys.readouterr().out == (
        f"GATE FAIL {head}\nFull gate requires a completed review with findings for this commit.\n"
    )
    assert repo.calls == []

    def run_approved(command, *_args, **_kwargs):
        assert command == json.loads(rendered.removeprefix("Gate argv: "))
        return repo.invoke(*command[6:])

    monkeypatch.setattr(approved_gate, "run_quiet", run_approved)
    assert approval("bind", "--id", ident) == 0
    assert approval("execute", "--id", ident) == 0
    assert len(repo.calls) == 2
    assert read(repo.root, head, "review") == review | {"commit": head, "reused_from": parent}
    assert read(repo.root, head, "full_gate") == {"commit": head, "line": PASS, "accepted": [LOCATION]}
    assert repo.publish(TARGET) == 0


@pytest.mark.parametrize(
    "problem",
    ["no-review", "invalid-source", "self-source", "number-clean", "accepted-object", "accepted-invalid", "empty"],
)
def test_publisher_requires_valid_acceptance_on_reused_reviews(repo, capsys, problem):
    parent, review = proposed(repo, accepted=True)
    move(repo)
    head = commit(repo.clone, "lock")
    copied = review | {"commit": head, "reused_from": parent}
    accepted = {"accepted-object": {LOCATION: True}, "accepted-invalid": [LOCATION, {}], "empty": []}.get(
        problem, [LOCATION]
    )
    receipt(repo.root, head, "full_gate", {"commit": head, "line": PASS, "accepted": accepted})
    if problem != "no-review":
        updates = {
            "invalid-source": {"reused_from": "junk"},
            "self-source": {"reused_from": head},
            "number-clean": {"clean": 0},
        }.get(problem, {})
        receipt(repo.root, head, "review", copied | updates)
    assert repo.publish(TARGET) == 1
    assert capsys.readouterr().err == REVIEW_REQUIRED + "\n"


def test_multiple_moves_with_the_same_blob_and_an_executable(repo):
    proposed(repo)
    second_source = "checks/proposed/another/test_same.py"
    third_source = "checks/proposed/another/test_executable.py"
    third_target = "checks/locked/gate/test_executable.py"
    put(repo.clone, second_source, BODY)
    put(repo.clone, third_source, BODY)
    git(repo.clone, "add", "-A")
    git(repo.clone, "update-index", "--chmod=+x", third_source)
    git(repo.clone, "commit", "-qm", "multiple proposed tests")
    parent = git(repo.clone, "rev-parse", "HEAD")
    receipt(
        repo.root,
        parent,
        "review",
        {"commit": parent, "completed": True, "clean": True, "counts": {"high": 0, "medium": 0, "low": 0}},
    )
    move(repo)
    move(repo, second_source, SECOND)
    move(repo, third_source, third_target)
    git(repo.clone, "update-index", "--chmod=+x", third_target)
    git(repo.clone, "commit", "-qm", "lock three tests")
    head = git(repo.clone, "rev-parse", "HEAD")
    assert repo.invoke(*FULL, SECOND, third_target) == 0
    assert len(repo.calls) == 2
    assert read(repo.root, head, "review")["reused_from"] == parent
    assert read(repo.root, head, "full_gate") == {"commit": head, "line": PASS}


def test_existing_head_review_still_controls_admission(repo, capsys):
    _, review = proposed(repo)
    move(repo)
    head = commit(repo.clone, "lock")
    receipt(repo.root, head, "review", review | {"commit": head, "clean": False})
    assert repo.invoke(*FULL) == 1
    assert capsys.readouterr().out == f"GATE FAIL {head}\n{REVIEW_REQUIRED}\n"
    receipt(repo.root, head, "review", review | {"commit": head})
    assert repo.invoke(*FULL) == 0
    assert len(repo.calls) == 2
    assert read(repo.root, head, "review") == review | {"commit": head}
    assert read(repo.root, head, "full_gate") == {"commit": head, "line": PASS}
    assert session_checks.clean_counts(repo.root / "runs/host" / head, head) == {"high": 0, "medium": 0, "low": 0}
