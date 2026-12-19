"""Coverage requires finished master tests and review of every diff part."""

import datetime as dt
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = next(parent for parent in Path(__file__).resolve().parents if (parent / "pyproject.toml").is_file())
DAY = dt.date(2026, 1, 15)
STARTED = dt.datetime(2026, 1, 16, 2, 0)
MASTER = "github/master"
PASSED = (MASTER, "passed: 3 passed in 1s")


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
        monkeypatch.setenv(f"GIT_{k}_DATE", f"{DAY.isoformat()}T12:00:00+00:00")
    monkeypatch.setattr(mod, "REPO", repo)
    mod.test_repo = repo
    mod.test_out = tmp_path / "out"
    return mod


def review(nr, *, done=0, total=0, skipped=(), tests=(), notes=(), **kwargs):
    r = nr.Review(DAY, **kwargs)
    r.parts_done, r.parts_total, r.skipped = done, total, list(skipped)
    r.tests, r.notes = list(tests), list(notes)
    return r


def coverage(nr, r):
    lines = nr.render(r, STARTED).splitlines()
    i = lines.index("## Result")
    assert lines[i + 1] == ""
    assert lines[i + 2].startswith("All good")
    assert lines[i + 3] == nr.coverage_line(r)
    assert lines[i + 4].startswith("- Commits unreviewed: ")
    return lines[i + 3]


def skip(reason, n=1):
    return [f"a: x.py (part {k} of {n}), {reason}" for k in range(1, n + 1)]


@pytest.mark.parametrize("master_result", ["passed: 3 passed", "FAILED (exit 1): 1 failed, 2 passed"])
def test_complete_when_every_part_reviewed_and_master_finished(nr, master_result):
    r = review(nr, done=2, total=2, branches={"a": [], "b": []}, tests=[(MASTER, master_result), ("a", "timed out")])
    assert coverage(nr, r) == "Coverage: complete (2 of 2 diff parts reviewed; master tests finished)"


def test_partial_lists_skip_counts_and_master_timeout(nr):
    skipped = skip("time budget used up", 4) + skip("model error: TimeoutError('slow')", 2) + ["a: y.py (part 1 of 1)"]
    r = review(nr, done=2, total=9, skipped=skipped, tests=[(MASTER, "timed out after 20 min")])
    assert coverage(nr, r) == (
        "Coverage: partial (2 of 9 diff parts reviewed; 7 skipped: 4 time budget used up, 2 model error, "
        "1 other/unknown; master tests did not finish (timed out))"
    )


@pytest.mark.parametrize("skipped", [[], ["a: x.py (part 1 of 1)", "a: y.py (part 1 of 1)"]])
def test_ollama_not_reachable_counts_every_skip(nr, skipped):
    r = review(
        nr,
        total=2,
        skipped=skipped,
        tests=[PASSED],
        notes=["Ollama not reachable at http://localhost:11434: model review skipped."],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (0 of 2 diff parts reviewed; 2 skipped: 2 Ollama not reachable; master tests finished)"
    )


def test_even_an_empty_night_requires_finished_master_tests(nr):
    r = review(nr)
    assert coverage(nr, r) == "Coverage: partial (0 of 0 diff parts reviewed; master tests did not finish (no result))"
    r.tests = [PASSED]
    assert coverage(nr, r) == "Coverage: complete (0 of 0 diff parts reviewed; master tests finished)"


def test_commits_without_diff_parts(nr):
    r = review(nr, branches={"a": ["0" * 40]}, commits=[("abc1234", "work")], tests=[PASSED])
    assert coverage(nr, r) == "Coverage: complete (0 of 0 diff parts reviewed; master tests finished)"


def test_no_model_is_partial(nr):
    r = review(nr, total=3, tests=[PASSED], model_disabled=True)
    assert coverage(nr, r) == (
        "Coverage: partial (0 of 3 diff parts reviewed; model review disabled (--no-model); master tests finished)"
    )


def test_only_uncommitted_work_all_parts_reviewed(nr):
    r = review(nr, done=1, total=1, uncommitted=["a.py"], tests=[PASSED])
    assert coverage(nr, r) == "Coverage: complete (1 of 1 diff parts reviewed; master tests finished)"


def test_only_summaries_one_part_skipped(nr):
    r = review(
        nr,
        done=1,
        total=2,
        skipped=skip("time budget used up"),
        tests=[PASSED],
        summaries=[("2026-01-15T1200_x", "- Asked: x")],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (1 of 2 diff parts reviewed; 1 skipped: 1 time budget used up; master tests finished)"
    )


@pytest.mark.parametrize(
    ("result", "reason"),
    [
        ([], "no result"),
        ([(MASTER, "FAILED (exit 2): Interrupted: 1 error during collection")], "pytest exit 2"),
        ([(MASTER, "no tests collected")], "no tests collected"),
        ([(MASTER, "no pyproject.toml yet: no tests to run")], "no pyproject.toml"),
        ([(MASTER, "could not run")], "could not run"),
    ],
)
def test_completed_diff_still_needs_finished_master_tests(nr, result, reason):
    r = review(nr, done=1, total=1, tests=[("feat/topic", "passed: 1 passed"), *result])
    assert coverage(nr, r) == f"Coverage: partial (1 of 1 diff parts reviewed; master tests did not finish ({reason}))"


def test_model_error_text_with_a_closing_bracket_is_still_a_model_error(nr):
    r = review(
        nr,
        done=1,
        total=2,
        skipped=["a: x.py (part 2 of 2), model error: ValueError('a), b')"],
        tests=[PASSED],
    )
    assert coverage(nr, r) == (
        "Coverage: partial (1 of 2 diff parts reviewed; 1 skipped: 1 model error; master tests finished)"
    )


def test_test_runner_crash_still_reviews_parts(nr, monkeypatch):
    repo = nr.test_repo

    def git(*args):
        return subprocess.run(["git", *args], cwd=repo, capture_output=True, check=True)

    git("init", "-q", "-b", "fixture")
    git("symbolic-ref", "HEAD", "refs/remotes/github/master")
    (repo / "a.py").write_text("x = 1\n", encoding="utf-8", newline="\n")
    git("add", "a.py")
    git("commit", "-q", "-m", "work")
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

    assert nr.main() == 0
    report = (nr.test_out / f"{DAY.isoformat()}.md").read_text(encoding="utf-8")
    assert "Coverage: partial (1 of 1 diff parts reviewed; master tests did not finish (could not run))\n" in report
    assert report.count("Coverage:") == 1
