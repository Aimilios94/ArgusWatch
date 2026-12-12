"""Nightly review, pilot 1 (4 Dec): a coverage line under "## Result".

From the acceptance list in runs/2026-12-04T2010_pilot1-coverage/spec.md (Codex, via ChatGPT).
Complete = every diff part reviewed by the model and tests ran on every branch with new commits;
otherwise partial, with the reasons. Cases 1-7 use hand-built Review objects (no git, no model);
case 8 runs main() with fakes in a throwaway git repo, so it also runs in the nightly's git-archive copy.
"""

import datetime as dt
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DAY = dt.date(2026, 1, 15)
STARTED = dt.datetime(2026, 1, 16, 2, 0)


@pytest.fixture
def nr(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("nightly_review", ROOT / "scripts" / "nightly_review.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "nightly_review", mod)  # dataclasses look the module up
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
    mod.test_repo = repo
    mod.test_out = tmp_path / "out"
    return mod


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def review(
    nr, *, done=0, total=0, skipped=(), branches=(), tests=(), notes=(), commits=True, uncommitted=(), summaries=()
):
    r = nr.Review(DAY)
    r.parts_done, r.parts_total, r.skipped = done, total, list(skipped)
    r.branches = {b: ["0" * 40] for b in branches}
    r.tests, r.notes = list(tests), list(notes)
    r.commits = [("abc1234", "work")] if commits else []
    r.uncommitted, r.summaries = list(uncommitted), list(summaries)
    return r


def coverage(nr, r) -> str:
    """The coverage line: what coverage_line() returns, and where render() puts it (right after the result)."""
    lines = nr.render(r, STARTED).splitlines()
    i = lines.index("## Result")
    assert lines[i + 1] == ""
    assert lines[i + 2].startswith(("All good", "1 finding", "2 finding", "3 finding")) or lines[i + 2][0].isdigit()
    assert lines[i + 4] == ""  # one line only, then the blank line before "## What was reviewed"
    assert lines[i + 3] == nr.coverage_line(r)
    return lines[i + 3]


def skip(reason: str, n: int = 1) -> list[str]:
    return [f"a: x.py (part {k} of {n}), {reason}" for k in range(1, n + 1)]


# --- 1. complete ---------------------------------------------------------------------


def test_1_complete_when_every_part_reviewed_and_every_branch_tested(nr):
    r = review(
        nr,
        done=2,
        total=2,
        branches=["a", "b"],
        tests=[("a", "passed: 3 passed in 1s"), ("b", "FAILED (exit 1): 1 failed, 2 passed in 1s")],
    )
    assert coverage(nr, r) == "Coverage: complete (2 of 2 diff parts reviewed; tests ran on 2 of 2 branches)"


# --- 2. every skip reason and every not-run test result ------------------------------


def test_2_partial_lists_skip_counts_and_branches_without_tests(nr):
    skipped = (
        skip("time budget used up", 4) + skip("model error: TimeoutError('slow')", 2) + ["a: y.py (part 1 of 1)"]
    )  # no reason given: other/unknown
    tests = [
        ("a", "passed: 3 passed in 1s"),
        ("b", "no tests collected: no tests ran in 0.01s"),
        ("c", "no pyproject.toml yet: no tests to run"),
        ("d", "timed out after 10 min"),
        ("e", "could not run: OSError('disk full')"),
    ]
    r = review(nr, done=2, total=9, skipped=skipped, branches=["a", "b", "c", "d", "e"], tests=tests)
    assert coverage(nr, r) == (
        "Coverage: partial (2 of 9 diff parts reviewed; 7 skipped: 4 time budget used up, 2 model error, "
        "1 other/unknown; tests ran on 1 of 5 branches; tests not run: b (no tests collected), "
        "c (no pyproject.toml), d (timed out), e (could not run))"
    )


# --- 3. Ollama not reachable ---------------------------------------------------------


def test_3_ollama_not_reachable_counts_every_skip(nr):
    r = review(
        nr,
        done=0,
        total=2,
        skipped=["a: x.py (part 1 of 1)", "a: y.py (part 1 of 1)"],
        branches=["a"],
        tests=[("a", "passed: 3 passed in 1s")],
        notes=["Ollama not reachable at http://localhost:11434: model review skipped."],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (0 of 2 diff parts reviewed; 2 skipped: 2 Ollama not reachable; "
        "tests ran on 1 of 1 branches)"
    )


# --- 4. nothing to review; no diff parts ---------------------------------------------


def test_4a_nothing_to_review_is_complete(nr):
    r = review(nr, commits=False)
    assert coverage(nr, r) == "Coverage: complete (nothing to review)"


def test_4b_commits_without_diff_parts(nr):
    r = review(nr, done=0, total=0, branches=["a"], tests=[("a", "passed: 3 passed in 1s")])
    assert coverage(nr, r) == "Coverage: complete (no diff parts to review; tests ran on 1 of 1 branches)"


# --- 5. --no-model -------------------------------------------------------------------


def test_5_no_model_is_partial(nr):
    r = review(
        nr,
        done=0,
        total=3,
        branches=["a"],
        tests=[("a", "passed: 3 passed in 1s")],
        notes=["Model review turned off (--no-model)."],
    )
    assert coverage(nr, r) == ("Coverage: partial (model review disabled (--no-model); tests ran on 1 of 1 branches)")


# --- 6. work without new-commit branches ---------------------------------------------


def test_6a_only_uncommitted_work_all_parts_reviewed(nr):
    r = review(nr, done=1, total=1, commits=False, uncommitted=["a.py"])
    assert coverage(nr, r) == "Coverage: complete (1 of 1 diff parts reviewed; no new-commit branches to test)"


def test_6b_only_summaries_one_part_skipped(nr):
    r = review(
        nr,
        done=1,
        total=2,
        skipped=skip("time budget used up"),
        commits=False,
        summaries=[("2026-01-15T1200_x", "- Asked: x")],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (1 of 2 diff parts reviewed; 1 skipped: 1 time budget used up; "
        "no new-commit branches to test)"
    )


# --- 7. branches with no test result: sorted, at most five shown ---------------------


def test_7_missing_test_results_are_sorted_and_capped_at_five(nr):
    r = review(nr, done=1, total=1, branches=["f", "c", "a", "e", "b", "d"])
    assert coverage(nr, r) == (
        "Coverage: partial (1 of 1 diff parts reviewed; tests ran on 0 of 6 branches; tests not run: "
        "a (no result), b (no result), c (no result), d (no result), e (no result), and 1 more)"
    )


# --- 9. a pytest exit code other than 0, 1 or 5 (not in the spec's list; added 4 Dec) ---


def test_9_other_pytest_exit_code_counts_as_not_run(nr):
    r = review(
        nr,
        done=1,
        total=1,
        branches=["a", "b"],
        tests=[("a", "passed: 3 passed in 1s"), ("b", "FAILED (exit 2): Interrupted: 1 error during collection")],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (1 of 1 diff parts reviewed; tests ran on 1 of 2 branches; tests not run: b (pytest exit 2))"
    )


# --- 10, 11. from Vibe's review of the pilot (fix round, 4 Dec) ----------------------


def test_10_model_error_text_with_a_closing_bracket_is_still_a_model_error(nr):
    r = review(
        nr,
        done=1,
        total=2,
        skipped=["a: x.py (part 2 of 2), model error: ValueError('a), b')"],
        branches=["a"],
        tests=[("a", "passed: 3 passed in 1s")],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (1 of 2 diff parts reviewed; 1 skipped: 1 model error; tests ran on 1 of 1 branches)"
    )


def test_11_ollama_note_with_no_skipped_entries_counts_as_ollama(nr):
    r = review(
        nr,
        done=0,
        total=2,
        branches=["a"],
        tests=[("a", "passed: 3 passed in 1s")],
        notes=["Ollama not reachable at http://localhost:11434: model review skipped."],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (0 of 2 diff parts reviewed; 2 skipped: 2 Ollama not reachable; "
        "tests ran on 1 of 1 branches)"
    )


# --- 8. end to end: the crash report -------------------------------------------------


def test_8_crash_report_says_partial_review_crashed(nr, monkeypatch):
    repo = nr.test_repo
    git(repo, "init", "-q", "-b", "fixture")
    git(repo, "symbolic-ref", "HEAD", "refs/remotes/github/master")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    git(repo, "add", "a.py")
    git(repo, "commit", "-q", "-m", "work")
    monkeypatch.setattr(nr, "ollama_up", lambda: True)
    monkeypatch.setattr(nr, "ask_model", lambda *a: [])

    def broken_tests(review):
        raise RuntimeError("unexpected")

    monkeypatch.setattr(nr, "run_tests", broken_tests)
    monkeypatch.setattr(
        sys,
        "argv",
        ["nightly_review.py", "--repo", str(repo), "--out-dir", str(nr.test_out), "--date", DAY.isoformat()],
    )
    nr.main()
    text = (nr.test_out / f"{DAY.isoformat()}.md").read_text(encoding="utf-8")
    assert "The review crashed; nothing was changed.\nCoverage: partial (review crashed)\n" in text
    assert text.count("Coverage:") == 1
