import json
import subprocess

import pytest

from scripts import session_checks as checks
from scripts.session_host import check_clone

COMMIT = "a" * 40
BASE = "b" * 40


@pytest.fixture
def host(tmp_path):
    root, clone, gate = (tmp_path / name for name in ("main", "clone", "gate"))
    root.mkdir()
    clone.mkdir()
    directory = root / "runs/host" / COMMIT
    calls = []
    replies = {"review": "NO FINDINGS\n", "exit": 0, "diff": b"diff about x", "ref": None}

    def runner(command, **kw):
        assert kw["cwd"] == root
        assert kw["env"]["UV_NO_ENV_FILE"] == "1"
        assert not kw.get("shell")
        assert str(clone) not in command or command[:2] == ["git", "fetch"]
        calls.append(command)
        out, code = "", 0
        if command[:2] == ["git", "fetch"]:
            out = f"* {'0' * 40} {COMMIT} FETCH_HEAD"
        elif command[:3] == ["git", "worktree", "add"]:
            gate.mkdir()
        elif command[0] == "docker":
            (gate / ".venv-linux/bin").mkdir(parents=True)
        elif command[:2] == ["git", "rev-parse"]:
            out = COMMIT
        elif command[:2] == ["git", "merge-base"]:
            out = BASE
        elif command[:2] == ["git", "diff"]:
            kw["stdout"].write(replies["diff"])
        elif command[:3] == ["git", "worktree", "list"] and replies["ref"]:
            out = f"worktree {tmp_path / 'review'}\0branch refs/heads/{replies['ref']}\0\0"
        elif command[0] == "vibe":
            replies["ref"] = "vibe/" + command[2]
            out, code = replies["review"], replies["exit"]
        elif str(root / "scripts/gate.py") in command:
            out = "GATE PARTIAL win=skipped" if "--linux-only" in command else "GATE PASS win=1/0/0"
        return subprocess.CompletedProcess(command, code, out, "")

    def invoke(action, *args):
        return checks.main([action, "--branch", *args], root, clone, check_clone, checkout=gate, runner=runner)

    return invoke, calls, replies, clone, directory


@pytest.mark.parametrize("branch", ["master", "feat/-bad", "feat/a..b", "feat/a b", "feat/a:refs/heads/x", "chore/"])
def test_invalid_branch(host, branch):
    invoke, calls, *_ = host
    assert invoke("gate", branch) == 1
    assert calls == []


@pytest.mark.parametrize(
    ("output", "code", "completed", "clean"),
    [
        ("NO FINDINGS", 0, True, True),
        ("SEVERITY: low | a.py:1 | typo", 0, True, True),
        ("SEVERITY: medium | a.py:1 | unsafe", 0, True, False),
        ("", 0, False, False),
        ("NO FINDINGS\nextra", 0, False, False),
        ("NO FINDINGS", 2, False, False),
        ("SEVERITY: low | a.py | missing line", 0, False, False),
    ],
)
def test_review_and_full_gate(host, output, code, completed, clean):
    invoke, calls, replies, clone, directory = host
    replies.update(review=output, exit=code)
    assert invoke("review", "feat/x") == int(not completed)
    record = json.loads((directory / "review.json").read_text())
    assert record["clean"] is clean and record["commit"] == COMMIT
    assert record["counts"] == {"low": int("low | a.py:1" in output), "medium": int("medium" in output), "high": 0}
    assert record["model"] == "default" and record["seconds"] >= 0
    vibe = next(call for call in calls if call[0] == "vibe")
    name = vibe[2]
    assert not name.startswith("vibe")
    assert vibe == [
        "vibe",
        "--worktree",
        name,
        "--prompt-file",
        str(directory / "prompt.txt"),
        "--max-turns",
        "6",
        "--max-price",
        "0.5",
        "--time-limit",
        "900",
        "--output-dir",
        str(directory / name),
    ]
    assert calls[-2] == ["git", "worktree", "remove", str(clone.parent / "review")]
    assert calls[-1] == ["git", "branch", "-d", "vibe/" + name]
    assert "diff about x" in (directory / "prompt.txt").read_text()
    assert invoke("gate", "feat/x", "--full") == int(not clean)
    assert any(call[0] == "docker" for call in calls) is clean


def test_gate_options(host):
    invoke, calls, _, clone, directory = host
    assert invoke("gate", "chore/a", "--scope", "x", "y", "--allow-locked", "z") == 0
    assert calls[0][-2:] == [str(clone), "refs/heads/chore/a"]
    assert calls[-1][-6:] == ["--scope", "x", "y", "--allow-locked", "z", "--linux-only"]
    docker = next(call for call in calls if call[0] == "docker")
    assert docker.count("-v") == 1 and "--env-file" not in docker
    assert "UV_PROJECT_ENVIRONMENT=.venv-linux" in docker and "arguswatch-codex:local" in docker
    assert (directory / "gate.txt").read_text().startswith("GATE PARTIAL")


def test_missing_or_wrong_commit(host):
    invoke, calls, _, _, directory = host
    assert invoke("gate", "feat/x", "--full") == 1
    (directory / "review.json").write_text(
        json.dumps({"clean": True, "commit": BASE, "counts": {"high": 0, "medium": 0, "low": 0}}), newline="\n"
    )
    assert invoke("gate", "feat/x", "--full") == 1
    assert all(call[0] == "git" for call in calls)


@pytest.mark.parametrize("component", ["runs", "runs/host", f"runs/host/{COMMIT}.txt"])
def test_linked_result_refused(host, component, tmp_path):
    invoke, calls, _, clone, _ = host
    path = clone / component
    path.parent.mkdir(parents=True, exist_ok=True)
    target = tmp_path / "outside"
    try:
        path.symlink_to(target, target_is_directory=path.suffix != ".txt")
    except OSError:
        pytest.skip("symlinks unavailable")
    assert invoke("review", "feat/x") == 1
    assert not target.exists() and all(call[0] == "git" for call in calls)


@pytest.mark.parametrize("size", [20_000, 20_001])
def test_summary_size(host, size, capsys):
    invoke, _, replies, clone, directory = host
    prefix = "SEVERITY: low | a.py:1 | "
    replies["review"] = prefix + "x" * (size - len(f"REVIEW CLEAN {COMMIT}\n{prefix}\n"))
    assert invoke("review", "feat/x") == 0
    summary = (clone / "runs/host" / (COMMIT + ".txt")).read_text()
    assert summary == capsys.readouterr().out == (directory / "summary.txt").read_text()
    assert len(summary) == 20_000
    assert summary.endswith("[cut]\n") is (size > 20_000)


def test_oversized_prompt_revokes_old_review(host):
    invoke, calls, replies, _, directory = host
    assert invoke("review", "feat/x") == 0
    replies["diff"] = b"x" * 80_001
    assert invoke("review", "feat/x") == 1
    assert "Diff too big" in (directory / "summary.txt").read_text()
    assert sum(call[0] == "vibe" for call in calls) == 1
    assert invoke("gate", "feat/x", "--full") == 1


def test_real_fetch_and_detached_checkout_reuse(tmp_path):
    root, clone, gate = (tmp_path / name for name in ("main", "clone", "gate"))

    def git(*args):
        return subprocess.run(["git", *map(str, args)], cwd=tmp_path, check=True, capture_output=True, text=True)

    git("init", "-b", "master", root)
    (root / "tracked").write_bytes(b"approved")
    git("-C", root, "add", "tracked")
    git("-C", root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "base")
    git("-C", root, "branch", "feat/test")
    git("clone", "--bare", root, clone)
    commit = git("-C", root, "rev-parse", "master").stdout.strip()
    for attempt in range(2):

        def runner(command, *, attempt=attempt, check, **kw):
            assert kw["cwd"] == root
            if command[0] == "git":
                assert str(clone) not in command or command[1] == "fetch"
                return subprocess.run(command, check=check, **kw)
            if command[0] == "docker":
                assert not (gate / ".git").exists() and not (gate / ".venv").exists()
                assert not (gate / "old").exists()
                (gate / "tracked").write_bytes(b"modified during sync")
                (gate / "junk").touch()
                (gate / ".venv").mkdir()
                (gate / ".venv/unsafe").touch()
                (gate / ".venv-linux/bin").mkdir(parents=True, exist_ok=True)
                output = ""
            else:
                assert not (gate / "junk").exists() and not (gate / ".venv/unsafe").exists()
                assert (gate / "tracked").read_bytes() == b"approved"
                assert git("-C", gate, "rev-parse", "HEAD").stdout.strip() == commit
                assert git("-C", gate, "branch", "--show-current").stdout.strip() == ""
                assert (gate / ".venv/keep").exists() == bool(attempt)
                output = "GATE PARTIAL win=skipped"
            return subprocess.CompletedProcess(command, 0, output, "")

        assert (
            checks.main(["gate", "--branch", "feat/test"], root, clone, check_clone, checkout=gate, runner=runner) == 0
        )
        if attempt == 0:
            (gate / ".venv").mkdir()
            (gate / ".venv/keep").touch()
            (gate / "old").touch()
            (gate / "tracked").write_bytes(b"leftover")


def test_host_lint_uses_trusted_import_and_config(tmp_path, monkeypatch):
    from scripts import gate

    source = tmp_path / "example.py"
    source.touch()
    calls = []

    def lint(command, **kw):
        assert kw["cwd"] == gate.ROOT
        assert command[1:4] == ["-I", "-m", "ruff"]
        assert command[command.index("--config") + 1] == str(gate.ROOT / "pyproject.toml")
        assert command[-2:] == ["--", str(source)]
        calls.append(command[4])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", lint)
    assert gate.ruff(tmp_path, ["example.py"]) == []
    assert calls == ["check", "format"]
