import io
import json
import os
import stat
import subprocess
import sys
from types import SimpleNamespace

import pytest

from scripts import publish_pr as publisher

BRANCH = "feat/release"
PASS = "GATE PASS win=11/0/2 linux=12/0/1 ruff=ok newline=ok scope=ok locked=ok parity=ok"


@pytest.fixture
def repos(tmp_path):
    root, clone, origin = (tmp_path / name for name in ("main", "clone", "origin.git"))

    def git(directory, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Owner", "-c", "user.email=owner@example.invalid", *map(str, args)],
            cwd=directory,
            capture_output=True,
            check=True,
            text=True,
        ).stdout.strip()

    git(tmp_path, "init", "--bare", "-b", "master", origin)
    git(tmp_path, "clone", "--origin", "github", origin, root)
    git(root, "commit", "--allow-empty", "-m", "base")
    git(root, "push", "github", "HEAD:refs/heads/master")
    git(tmp_path, "clone", origin, clone)
    git(clone, "switch", "-c", BRANCH)
    git(root, "branch", "-m", "feat/main")
    git(clone, "branch", "-d", "master")
    git(clone, "remote", "remove", "origin")
    git(clone, "fetch", str(root), "refs/remotes/github/master:refs/remotes/github/master")
    # The unrelated checked-out branch must not affect publication.
    git(root, "commit", "--allow-empty", "-m", "local only")
    calls = []
    gh = {"list": "[]", "create": "", "body": ""}

    def runner(command, *, check, **kw):
        assert kw["cwd"] == root and "-C" not in command
        calls.append(command)
        if command[:3] == ["git", "remote", "get-url"]:
            out = "git@github.com:owner/repo.git"
        elif command[0] == "gh":
            out = gh[command[2]]
            if command[2] == "create":
                gh["body"] = kw["input"]
            if out is None:
                raise subprocess.CalledProcessError(1, command, stderr="private diagnostic")
        else:
            return subprocess.run(command, check=check, **kw)
        return subprocess.CompletedProcess(command, 0, out, "")

    def commit(subject):
        git(clone, "add", "-A")
        git(clone, "commit", "--allow-empty", "-m", subject)
        tip = git(clone, "rev-parse", "HEAD")
        directory = root / "runs/host" / tip
        directory.mkdir(parents=True)
        for name, data in (
            ("review", {"commit": tip, "clean": True, "counts": {"high": 0, "medium": 0, "low": 1}}),
            ("full_gate", {"commit": tip, "line": PASS}),
        ):
            (directory / (name + ".json")).write_bytes(json.dumps(data).encode())
        return directory

    def publish(*args, branch=BRANCH):
        return publisher.main(["--branch", branch, *args], root=root, clone=clone, runner=runner)

    return root, clone, origin, git, calls, gh, commit, publish


def test_publish_retry_and_reuse(repos, capsys):
    _, clone, origin, git, calls, gh, commit, publish = repos
    (clone / "feature.txt").write_bytes(b"ready")
    tip = commit("deliver feature").name
    assert publish("--print") == 0
    output = capsys.readouterr().out
    assert all(value in output for value in (BRANCH, tip, "deliver feature", "feature.txt"))
    assert not any(c[0] == "gh" or c[:2] == ["git", "push"] for c in calls)
    gh["create"] = None
    assert publish() == 1
    err = capsys.readouterr().err
    assert "https://github.com/owner/repo/compare/master...feat/release" in err
    assert "private diagnostic" not in err
    assert git(origin, "rev-parse", BRANCH) == tip
    gh["create"] = ""
    gh["list"] = '[{"number":11,"isCrossRepository":true}]'
    assert publish("--title", "Owner title") == 0
    assert calls[-1][:3] == ["gh", "pr", "create"]
    assert "Owner title" in calls[-1]
    assert calls[-1][calls[-1].index("--base") + 1] == "master"  # GitHub API branch name
    assert calls[-1][-2:] == ["--body-file", "-"]
    assert all(value in gh["body"] for value in ("deliver feature", "low=1", PASS))
    gh["list"] = '[{"number":12,"isCrossRepository":false}]'
    assert publish() == 0
    assert calls[-1][:3] == ["gh", "pr", "list"]
    assert [c for c in calls if c[:2] == ["git", "push"]] == [["git", "push", "github", tip + ":refs/heads/" + BRANCH]]


def test_publish_cp1253_console(repos, monkeypatch):
    _, clone, _, _, _, _, commit, publish = repos
    (clone / "café.txt").write_bytes(b"ready")
    commit("deliver café Ω")
    with io.TextIOWrapper(io.BytesIO(), encoding="cp1253", errors="strict", newline="\n") as console:
        monkeypatch.setattr(sys, "stdout", console)
        assert publish("--print") == 0
        console.flush()
        assert console.buffer.getvalue().decode("cp1253").endswith("deliver caf? Ω\nChanged files\ncaf?.txt\n")


@pytest.mark.parametrize("branch", ["master", "fix/oops", "feat/a..b"])
def test_invalid_destination(repos, branch):
    *_, publish = repos
    assert publish(branch=branch) == 1


def test_base_must_be_contained_and_have_new_commits(repos, capsys):
    root, _, _, git, _, _, commit, publish = repos
    assert publish() == 1
    assert "extend github/master" in capsys.readouterr().err
    commit("feature")
    git(root, "push", "github", "HEAD:refs/heads/master")
    # Model another checkout advancing GitHub while the publisher still has the old tracking tip.
    git(root, "update-ref", "refs/remotes/github/master", "HEAD^")
    assert publish() == 1
    assert "extend github/master" in capsys.readouterr().err


@pytest.mark.parametrize("kind", ["env", "token", "link", "lock", "mixed-case-lock"])
def test_intermediate_changes(repos, kind):
    _, clone, _, git, _, _, commit, publish = repos
    name = {
        "env": ".env.local",
        "token": "config",
        "link": "link",
        "lock": "checks/locked/old.py",
        "mixed-case-lock": "Checks/Locked/x.py",
    }[kind]
    path = clone / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"ghp_" + b"A" * 36 if kind == "token" else b"file")
    if kind == "link":
        git(clone, "add", name)
        blob = git(clone, "rev-parse", ":" + name)
        git(clone, "update-index", "--cacheinfo", "120000," + blob + "," + name)
        git(clone, "commit", "-m", "link")
    else:
        commit("first")
    path.rename(clone / "moved")
    if kind == "token":
        (clone / "moved").unlink()
    commit("second")
    assert publish("--print") == 1
    if kind.endswith("lock"):
        assert publish("--print", "--allow-locked", "checks/locked/*") == 1
        assert publish("--print", "--allow-locked", name) == 0


def test_credential_in_commit_body_refused(repos, capsys):
    *_, commit, publish = repos
    fake_token = "ghp_" + "A" * 36
    commit(f"feature\n\nSynthetic credential {fake_token}")
    assert publish("--print") == 1
    captured = capsys.readouterr()
    assert captured.err == "Possible credential refused.\n"
    assert captured.out == ""


@pytest.mark.parametrize("line", ["Co-Authored-By: Example", "Generated by Example", "🤖 Generated with Example"])
def test_attribution_refused_before_push(repos, capsys, line):
    _, _, _, _, calls, _, commit, publish = repos
    commit(f"feature\n\n{line}")
    assert publish() == 1
    assert "attribution line" in capsys.readouterr().err
    assert not any(c[:2] == ["git", "push"] or c[0] == "gh" for c in calls)


@pytest.mark.parametrize(
    ("file", "change"),
    [
        ("review", {"commit": "b" * 40}),
        ("review", {"clean": False}),
        ("review", {"counts": {"high": 1}}),
        ("full_gate", {"line": PASS.replace("PASS", "PARTIAL")}),
        pytest.param("full_gate", {"line": PASS.removesuffix(" parity=ok")}, id="incomplete-pass"),
        ("full_gate", {"commit": "b" * 40}),
        ("full_gate", None),
    ],
)
def test_bad_evidence(repos, file, change):
    *_, commit, publish = repos
    record = commit("feature") / (file + ".json")
    if change is None:
        record.unlink()
    else:
        record.write_bytes(json.dumps(json.loads(record.read_bytes()) | change).encode())
    assert publish("--print") == 1


def test_symlinked_gate_receipt_refused(repos, capsys, monkeypatch):
    *_, commit, publish = repos
    record = commit("feature") / "full_gate.json"
    target = record.rename(record.with_suffix(".target"))
    try:
        record.symlink_to(target)
    except OSError:
        if os.name != "nt":
            raise
        # Windows can refuse symlink creation without developer mode or elevated rights.
        target.rename(record)
        original_lstat = type(record).lstat

        def lstat(path):
            return SimpleNamespace(st_mode=stat.S_IFLNK) if path == record else original_lstat(path)

        monkeypatch.setattr(type(record), "lstat", lstat)

    assert publish("--print") == 1
    assert capsys.readouterr().err == "Linked path refused.\n"


def test_divergent_remote_preserved(repos):
    root, _, origin, git, calls, _, commit, publish = repos
    git(root, "push", "github", "HEAD:refs/heads/" + BRANCH)
    previous = git(origin, "rev-parse", BRANCH)
    tip = commit("feature").name
    assert publish() == 1
    assert git(origin, "rev-parse", BRANCH) == previous
    assert calls[-1] == ["git", "push", "github", tip + ":refs/heads/" + BRANCH]
