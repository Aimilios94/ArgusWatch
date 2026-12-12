"""Nightly review: locked checks are read from git's raw, unquoted output (4 Dec, Vibe review).

- An approved replacement is low only if the locked file's new content is exactly the
  proposed version that left (deleted, or renamed away by git's rename detection).
- Paths git would quote (non-ASCII names) are still seen, committed or not.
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


def commit(repo: Path, msg: str) -> None:
    git(repo, "commit", "-q", "-m", msg)


def lock(repo: Path, proposed: str = PROPOSED, locked: str = LOCKED) -> None:
    """The approved way in: propose, then a plain git mv into checks/locked/."""
    write(repo, proposed, TEST)
    commit(repo, "propose")
    (repo / locked).parent.mkdir(parents=True, exist_ok=True)
    git(repo, "mv", proposed, locked)
    commit(repo, "lock")


def checked(nr):
    review = nr.Review(DAY)
    nr.collect_git(review, {})
    nr.check_locked(review)
    return review


def found(review) -> list[tuple[str, str]]:
    return [(f.severity, f.title) for f in review.findings]


# --- 1. low only for an exact content match ------------------------------------------


def test_edit_with_different_content_than_the_proposal_is_high(nr):
    repo = nr.test_repo
    lock(repo)
    write(repo, PROPOSED, NEW)
    commit(repo, "propose a new version")
    git(repo, "rm", "-q", PROPOSED)
    write(repo, LOCKED, TEST + "# something else\n")  # not the proposed version
    commit(repo, "drop the proposal, edit the locked check by hand")
    assert found(checked(nr)) == [("high", "Locked check changed")]


# --- 2. paths git would quote --------------------------------------------------------


def test_change_to_a_non_ascii_locked_check_is_flagged(nr):
    repo = nr.test_repo
    lock(repo, "checks/proposed/x/test_ü.py", "checks/locked/x/test_ü.py")
    write(repo, "checks/locked/x/test_ü.py", NEW)
    commit(repo, "edit")
    review = checked(nr)
    assert found(review) == [("high", "Locked check changed")]
    assert "checks/locked/x/test_ü.py" in review.findings[0].where


def test_uncommitted_change_to_a_non_ascii_locked_check_is_flagged(nr):
    repo = nr.test_repo
    lock(repo, "checks/proposed/x/test_ü.py", "checks/locked/x/test_ü.py")
    write(repo, "checks/locked/x/test_ü.py", NEW)  # staged, not committed
    review = checked(nr)
    assert found(review) == [("high", "Uncommitted change in locked checks")]
    assert "checks/locked/x/test_ü.py" in review.findings[0].where


# --- 3. the proposal renamed away by git's rename detection --------------------------


def test_replacement_is_low_when_git_pairs_the_proposal_with_another_file(nr):
    repo = nr.test_repo
    lock(repo)
    write(repo, PROPOSED, NEW)
    commit(repo, "propose a new version")
    git(repo, "mv", "-f", PROPOSED, LOCKED)
    write(repo, "checks/proposed/z/test_copy.py", NEW)  # same content: git reports a rename
    commit(repo, "replace, and keep a copy of the proposal elsewhere")
    status = git(repo, "show", "--name-status", "--format=", "HEAD")
    assert "R100\tchecks/proposed/x/test_b.py\tchecks/proposed/z/test_copy.py" in status  # the case under test
    assert found(checked(nr)) == [("low", "Locked check replaced")]
