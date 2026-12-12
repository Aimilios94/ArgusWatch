"""Nightly review: an approved move into checks/locked/ is not a finding (4 Dec).

Only a plain rename (R100, identical content) from checks/proposed/ into checks/locked/
passes. Every other change that touches a locked check stays flagged, including a move out.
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
TEST = "".join(f"def test_{i}():\n    assert {i} == {i}\n\n" for i in range(10))  # long enough for rename detection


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


def commit(repo: Path, path: str, text: str, msg: str) -> None:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", msg)


def move(repo: Path, src: str, dst: str, edit: str | None = None, keep_staged: bool = False) -> str:
    (repo / dst).parent.mkdir(parents=True, exist_ok=True)
    git(repo, "mv", src, dst)
    if edit is not None:
        (repo / dst).write_text(edit, encoding="utf-8", newline="\n")
        git(repo, "add", dst)
    if not keep_staged:
        git(repo, "commit", "-q", "-m", f"move {src}")
    return git(repo, "rev-parse", "--short=7", "HEAD")


def lock(repo: Path) -> None:
    """The approved way: propose, then a plain git mv into checks/locked/."""
    commit(repo, "checks/proposed/x/test_b.py", TEST, "propose")
    move(repo, "checks/proposed/x/test_b.py", "checks/locked/x/test_b.py")


def checked(nr):
    review = nr.Review(DAY)
    nr.collect_git(review, {})
    nr.check_locked(review)
    return review


def flagged(review) -> list[str]:
    return [f.title for f in review.findings]


# --- passes: the approved move -------------------------------------------------------


def test_plain_move_from_proposed_is_not_flagged(nr):
    lock(nr.test_repo)
    review = checked(nr)
    assert len(review.commits) == 2  # the day's commits were really reviewed
    assert flagged(review) == []
    assert not any("test_b.py" in n for n in review.notes)


def test_folder_move_from_proposed_is_not_flagged(nr):  # how the week 1 tests were locked
    commit(nr.test_repo, "checks/proposed/x/test_b.py", TEST, "propose b")
    commit(nr.test_repo, "checks/proposed/x/test_c.py", TEST + "# c\n", "propose c")
    move(nr.test_repo, "checks/proposed/x", "checks/locked/x")
    review = checked(nr)
    assert len(review.commits) == 3
    assert flagged(review) == []


# --- stays flagged: everything else --------------------------------------------------


def test_move_with_an_edit_is_flagged(nr):
    commit(nr.test_repo, "checks/proposed/x/test_b.py", TEST, "propose")
    move(nr.test_repo, "checks/proposed/x/test_b.py", "checks/locked/x/test_b.py", edit=TEST + "# edited\n")
    assert git(nr.test_repo, "show", "--name-status", "--format=", "HEAD").startswith("R")  # git saw a rename
    assert flagged(checked(nr)) == ["Locked check changed"]


def test_plain_move_from_outside_proposed_is_flagged(nr):
    commit(nr.test_repo, "tests/test_b.py", TEST, "add elsewhere")
    move(nr.test_repo, "tests/test_b.py", "checks/locked/x/test_b.py")
    assert flagged(checked(nr)) == ["Locked check changed"]


def test_rename_inside_locked_is_flagged(nr):
    lock(nr.test_repo)
    renamed = move(nr.test_repo, "checks/locked/x/test_b.py", "checks/locked/x/test_c.py")
    review = checked(nr)
    assert flagged(review) == ["Locked check changed"]
    assert review.findings[0].where.startswith(renamed)


def test_move_out_of_locked_is_flagged(nr):
    lock(nr.test_repo)
    moved_out = move(nr.test_repo, "checks/locked/x/test_b.py", "checks/proposed/x/test_b.py")
    review = checked(nr)
    assert flagged(review) == ["Locked check changed"]
    assert review.findings[0].where.startswith(moved_out)
    assert "checks/locked/x/test_b.py" in review.findings[0].where


def test_staged_move_out_of_locked_is_flagged(nr):
    lock(nr.test_repo)
    move(nr.test_repo, "checks/locked/x/test_b.py", "checks/proposed/x/test_b.py", keep_staged=True)
    review = checked(nr)
    assert flagged(review) == ["Uncommitted change in locked checks"]
    assert "checks/locked/x/test_b.py" in review.findings[0].where


def test_deleting_a_locked_check_is_flagged(nr):
    lock(nr.test_repo)
    git(nr.test_repo, "rm", "-q", "checks/locked/x/test_b.py")
    git(nr.test_repo, "commit", "-q", "-m", "delete")
    assert flagged(checked(nr)) == ["Locked check changed"]


def test_edit_after_the_move_is_flagged(nr):
    lock(nr.test_repo)
    commit(nr.test_repo, "checks/locked/x/test_b.py", TEST + "# edited\n", "edit")
    assert flagged(checked(nr)) == ["Locked check changed"]
