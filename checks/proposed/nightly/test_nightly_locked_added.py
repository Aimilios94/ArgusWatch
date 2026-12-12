"""Nightly review: a check added straight into checks/locked/ is a high finding (4 Dec).

Checks reach checks/locked/ only by an approved `git mv` from checks/proposed/; anything
added there another way (a new file, or a copy that leaves the proposed one behind) is a
high "Locked check added" finding, not a note.
Each test builds a throwaway git repo, so it also runs in the nightly's git-archive copy.
"""

import datetime as dt
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DAY = dt.date(2026, 1, 15)  # commits and review share one fixed day: no midnight race
TEST = "".join(f"def test_{i}():\n    assert {i} == {i}\n\n" for i in range(10))


@pytest.fixture
def nr(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("nightly_review", ROOT / "scripts" / "nightly_review.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "nightly_review", mod)
    spec.loader.exec_module(mod)
    repo = tmp_path / "repo"
    repo.mkdir()
    (tmp_path / "gitconfig").write_text("", encoding="utf-8", newline="\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "test")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "test@example.invalid")
        monkeypatch.setenv(f"GIT_{k}_DATE", f"{DAY.isoformat()}T12:00:00")
    monkeypatch.setattr(mod, "REPO", repo)
    git(repo, "init", "-q", "-b", "fixture")
    git(repo, "symbolic-ref", "HEAD", "refs/remotes/github/master")
    mod.test_repo = repo
    return mod


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def commit(repo: Path, path: str, text: str, msg: str) -> str:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "--short=7", "HEAD")


def checked(nr):
    review = nr.Review(DAY)
    nr.collect_git(review, {})
    nr.check_locked(review)
    return review


def test_check_added_straight_into_locked_is_a_high_finding(nr):
    added = commit(nr.test_repo, "checks/locked/x/test_b.py", TEST, "add straight into locked")
    review = checked(nr)
    assert len(review.commits) == 1  # the day's commit was really reviewed
    assert [(f.severity, f.title, f.source) for f in review.findings] == [("high", "Locked check added", "fixed check")]
    assert review.findings[0].where.startswith(added)
    assert "checks/locked/x/test_b.py" in review.findings[0].where
    assert not any("test_b.py" in n for n in review.notes)  # a finding now, no longer a note


def test_add_next_to_an_approved_move_is_still_flagged(nr):
    commit(nr.test_repo, "checks/proposed/x/test_b.py", TEST, "propose")
    (nr.test_repo / "checks" / "locked").mkdir()
    git(nr.test_repo, "mv", "checks/proposed/x", "checks/locked/x")  # approved move, staged
    commit(nr.test_repo, "checks/locked/x/test_c.py", TEST + "# c\n", "move b, add c in one commit")
    review = checked(nr)
    assert [f.title for f in review.findings] == ["Locked check added"]
    assert "test_c.py" in review.findings[0].where


def test_copy_from_proposed_into_locked_is_a_high_finding(nr):
    commit(nr.test_repo, "checks/proposed/x/test_b.py", TEST, "propose")
    copied = commit(nr.test_repo, "checks/locked/x/test_b.py", TEST, "copy instead of git mv")
    assert (nr.test_repo / "checks/proposed/x/test_b.py").exists()  # the proposed file stayed behind
    review = checked(nr)
    assert [f.title for f in review.findings] == ["Locked check added"]
    assert review.findings[0].where.startswith(copied)
