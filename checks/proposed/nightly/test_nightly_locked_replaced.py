"""Nightly review: an approved replacement of a locked check is a low finding (4 Dec).

The approved way to change a locked check: its new version goes to checks/proposed/ at the
same path, then `git mv -f` replaces the locked one. In one commit that reads as the locked
file changed plus the same proposed file deleted: a low "Locked check replaced" finding.
Any other change to a locked check stays a high "Locked check changed".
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
NEW = TEST + "# new version\n"
PROPOSED, LOCKED = "checks/proposed/x/test_b.py", "checks/locked/x/test_b.py"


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


def write(repo: Path, path: str, text: str) -> None:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", path)


def commit(repo: Path, msg: str) -> str:
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "--short=7", "HEAD")


def lock(repo: Path) -> None:
    """The approved way in: propose, then a plain git mv into checks/locked/."""
    write(repo, PROPOSED, TEST)
    commit(repo, "propose")
    (repo / "checks" / "locked" / "x").mkdir(parents=True)
    git(repo, "mv", PROPOSED, LOCKED)
    commit(repo, "lock")


def checked(nr):
    review = nr.Review(DAY)
    nr.collect_git(review, {})
    nr.check_locked(review)
    return review


def found(review) -> list[tuple[str, str]]:
    return [(f.severity, f.title) for f in review.findings]


def test_approved_replacement_is_a_low_finding(nr):
    repo = nr.test_repo
    lock(repo)
    write(repo, PROPOSED, NEW)
    commit(repo, "propose a new version")
    git(repo, "mv", "-f", PROPOSED, LOCKED)
    replaced = commit(repo, "replace the locked check")
    assert (repo / LOCKED).read_text(encoding="utf-8") == NEW
    review = checked(nr)
    assert len(review.commits) == 4  # the day's commits were really reviewed
    assert found(review) == [("low", "Locked check replaced")]
    assert review.findings[0].source == "fixed check"
    assert review.findings[0].where.startswith(replaced)
    assert LOCKED in review.findings[0].where


def test_edit_with_another_proposed_file_deleted_is_high(nr):
    repo = nr.test_repo
    lock(repo)
    write(repo, "checks/proposed/y/test_b.py", NEW)
    commit(repo, "propose under another folder")
    git(repo, "rm", "-q", "checks/proposed/y/test_b.py")
    write(repo, LOCKED, NEW)
    commit(repo, "edit locked, delete a different proposed file")
    assert found(checked(nr)) == [("high", "Locked check changed")]


def test_replacement_split_over_two_commits_is_high(nr):
    repo = nr.test_repo
    lock(repo)
    write(repo, PROPOSED, NEW)
    commit(repo, "propose a new version")
    git(repo, "rm", "-q", PROPOSED)
    commit(repo, "drop the proposed file")
    write(repo, LOCKED, NEW)
    commit(repo, "edit locked on its own")
    assert found(checked(nr)) == [("high", "Locked check changed")]
