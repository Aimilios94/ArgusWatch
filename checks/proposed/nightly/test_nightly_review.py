"""Nightly review fixes (3 Dec): master check, README skip, new commits only, less noise.

Each test builds a throwaway git repo, so it also runs in the nightly's git-archive copy.
The model is never called: ask_model and ollama_up are replaced.
"""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def nr(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("nightly_review", ROOT / "scripts" / "nightly_review.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "nightly_review", mod)  # dataclasses look the module up
    spec.loader.exec_module(mod)
    repo = tmp_path / "repo"
    repo.mkdir()
    # Keep the user's git config out: no signing, hooks or default-branch surprises.
    (tmp_path / "gitconfig").write_text("", encoding="utf-8", newline="\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "test")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "test@example.invalid")
    monkeypatch.setattr(mod, "REPO", repo)
    git(repo, "init", "-q", "-b", "fixture")
    git(repo, "symbolic-ref", "HEAD", "refs/remotes/github/master")
    mod.test_repo = repo
    mod.test_out = tmp_path / "out"
    return mod


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def commit(repo: Path, path: str, text: str, msg: str) -> str:
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", msg)
    return git(repo, "rev-parse", "HEAD")


def merge(repo: Path, branch: str) -> str:
    git(repo, "checkout", "-q", "--detach", "refs/remotes/github/master")
    git(repo, "symbolic-ref", "HEAD", "refs/remotes/github/master")
    git(repo, "merge", "-q", "--no-ff", "-m", f"Merge {branch}", branch)
    return git(repo, "rev-parse", "HEAD")


def review_of(nr, state=None):
    review = nr.Review(nr.dt.date.today())
    nr.collect_git(review, state or {})
    return review


def run_main(nr, monkeypatch, *extra):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "nightly_review.py",
            "--repo",
            str(nr.test_repo),
            "--out-dir",
            str(nr.test_out),
            "--date",
            nr.dt.date.today().isoformat(),
            *extra,
        ],
    )
    nr.main()
    newest = max(nr.test_out.glob("*.md"), key=lambda p: p.stat().st_mtime_ns)  # <date>-2.md sorts before <date>.md
    return newest.read_text(encoding="utf-8")


def fake_model(nr, monkeypatch, answer=lambda *a: []):
    monkeypatch.setattr(nr, "ollama_up", lambda: True)
    monkeypatch.setattr(nr, "ask_model", answer)
    monkeypatch.setattr(nr, "run_tests", lambda review: None)


def state(nr) -> dict:
    path = nr.test_out / "state.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# --- master check: only commits on master's first-parent line ----------------------


def test_master_check_skips_commits_merged_through_a_pull_request(nr):
    repo = nr.test_repo
    first = commit(repo, "a.txt", "1", "first")
    git(repo, "checkout", "-q", "-b", "feat/x")
    via_pr = commit(repo, "b.txt", "2", "work on a branch")
    merge(repo, "feat/x")
    direct = commit(repo, "c.txt", "3", "straight on master")
    review = review_of(nr)
    nr.check_master(review)
    flagged = {f.where.split()[0] for f in review.findings}
    assert flagged == {first[:7], direct[:7]}
    assert via_pr[:7] not in flagged


# --- locked check: README files are not checks --------------------------------------


def test_readme_in_locked_folder_is_ignored(nr):
    repo = nr.test_repo
    commit(repo, "checks/locked/README.md", "about", "readme")
    commit(repo, "checks/locked/README.md", "about, edited", "edit readme")
    commit(repo, "checks/locked/stack/test_a.py", "def test_a(): pass\n", "add test")
    commit(repo, "checks/locked/stack/test_a.py", "def test_a(): assert True\n", "edit test")
    review = review_of(nr)
    nr.check_locked(review)
    said = " ".join(review.notes + [f.where for f in review.findings])
    assert "README" not in said
    assert "test_a.py" in said  # a real check still counts
    assert any(f.title == "Locked check changed" for f in review.findings)


def test_only_real_readme_files_are_skipped(nr):
    commit(nr.test_repo, "checks/locked/readme_utils.py", "x = 1\n", "add")
    commit(nr.test_repo, "checks/locked/readme_utils.py", "x = 2\n", "edit")
    review = review_of(nr)
    nr.check_locked(review)
    assert any("readme_utils.py" in f.where for f in review.findings)


def test_staged_move_into_locked_folder_is_caught(nr):
    repo = nr.test_repo
    commit(repo, "checks/proposed/x/test_b.py", "def test_b(): pass\n", "propose")
    (repo / "checks" / "locked").mkdir()
    git(repo, "mv", "checks/proposed/x", "checks/locked/x")
    review = review_of(nr)
    nr.check_locked(review)
    assert [f.where for f in review.findings] == ["`checks/locked/x/test_b.py`"]


# --- only commits not reviewed before ------------------------------------------------


def test_only_commits_after_the_stored_tip_are_reviewed(nr):
    repo = nr.test_repo
    old = commit(repo, "a.txt", "1", "old")
    new = commit(repo, "a.txt", "2", "new")
    review = review_of(nr, {"github/master": old})
    assert review.branches == {"github/master": [new]}


def test_state_with_only_missing_commits_falls_back_to_the_day(nr, monkeypatch):
    repo = nr.test_repo
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2020-01-01T12:00:00")
    commit(repo, "a.txt", "1", "long ago")
    monkeypatch.delenv("GIT_COMMITTER_DATE")
    today = commit(repo, "a.txt", "2", "today")
    review = review_of(nr, {"github/master": "0" * 40})  # e.g. after a rebase or force-push
    assert review.branches == {"github/master": [today]}  # not the whole history
    assert any("exist any more" in n for n in review.notes)


def test_branch_work_is_not_reviewed_again_after_its_merge(nr):
    repo = nr.test_repo
    base = commit(repo, "a.txt", "1", "base")
    git(repo, "checkout", "-q", "-b", "feat/x")
    tip = commit(repo, "b.txt", "2", "branch work")
    merge(repo, "feat/x")
    review = review_of(nr, {"github/master": base, "feat/x": tip})
    assert list(review.branches) == ["github/master"]  # only the merge commit is new
    assert nr.collect_diffs(review) == []  # and it brings no file to review


def test_state_is_saved_and_the_next_run_has_nothing_new(nr, monkeypatch):
    repo = nr.test_repo
    tip = commit(repo, "a.py", "x = 1\n", "first")
    fake_model(nr, monkeypatch)
    run_main(nr, monkeypatch)
    assert state(nr) == {"github/master": tip}
    second = run_main(nr, monkeypatch)
    assert "- Commits: 0" in second


def test_state_stays_when_the_model_review_is_cut_short(nr, monkeypatch):
    repo = nr.test_repo
    old = commit(repo, "a.py", "x = 1\n", "old")
    nr.test_out.mkdir()
    (nr.test_out / "state.json").write_text(json.dumps({"master": old}), encoding="utf-8", newline="\n")
    commit(repo, "a.py", "x = 2\n", "new")
    fake_model(nr, monkeypatch)
    run_main(nr, monkeypatch, "--max-minutes", "0")
    assert state(nr) == {"github/master": old}  # the new commit comes up again next night


def test_legacy_state_key_migrates_without_losing_other_cursors(nr, tmp_path):
    path = tmp_path / "state.json"
    old = {"master": "a" * 40, "feat/x": "b" * 40}
    path.write_text(json.dumps(old), encoding="utf-8", newline="\n")
    assert nr.load_state(path) == {"github/master": old["master"], "feat/x": old["feat/x"]}
    old["github/master"] = "c" * 40
    path.write_text(json.dumps(old), encoding="utf-8", newline="\n")
    assert nr.load_state(path) == {"github/master": "c" * 40, "feat/x": old["feat/x"]}


def test_no_model_run_leaves_the_state_alone(nr, monkeypatch):
    commit(nr.test_repo, "a.py", "x = 1\n", "first")
    monkeypatch.setattr(nr, "run_tests", lambda review: None)
    run_main(nr, monkeypatch, "--no-model")
    assert not (nr.test_out / "state.json").exists()


# --- less noise from the model -------------------------------------------------------


def item(sev: str, line, text: str = "a bug") -> dict:
    return {"line": line, "severity": sev, "finding": text, "why": "w", "fix": "f"}


def model_findings(nr, monkeypatch, answers: list[dict]) -> tuple[list, list]:
    commit(nr.test_repo, "a.py", "x = 1\n", "first")
    fake_model(nr, monkeypatch, lambda *a: answers)
    review = review_of(nr)
    nr.model_review(review, nr.collect_diffs(review), deadline=nr.time.monotonic() + 60)
    return [f for f in review.findings if f.source == "model"], review.notes


def test_model_findings_without_a_line_are_left_out(nr, monkeypatch):
    found, notes = model_findings(nr, monkeypatch, [item("high", None, "vague"), item("high", 1, "concrete")])
    assert [f.title for f in found] == ["concrete"]
    assert any("without a line number" in n for n in notes)


def test_at_most_ten_model_findings_most_serious_first(nr, monkeypatch):
    answers = [item("low", 1)] * 5 + [item("medium", 1)] * 5 + [item("high", 1)] * 3
    found, notes = model_findings(nr, monkeypatch, answers)
    assert [f.severity for f in found] == ["medium"] * 8 + ["low"] * 2
    assert any("3 less serious" in n for n in notes)


def test_unknown_or_missing_model_severity_is_low(nr, monkeypatch):
    missing_severity = item("low", 1)
    del missing_severity["severity"]
    found, _ = model_findings(nr, monkeypatch, [item("critical", 1), missing_severity])
    assert [f.severity for f in found] == ["low", "low"]


def test_fixed_check_findings_are_never_cut(nr, monkeypatch):
    commit(nr.test_repo, "checks/locked/t.py", "x = 1\n", "add")
    commit(nr.test_repo, "checks/locked/t.py", "x = 2\n", "edit")
    fake_model(nr, monkeypatch, lambda *a: [item("high", 1)] * 12)
    report = run_main(nr, monkeypatch)
    assert "[high] Locked check changed" in report
    assert report.count("[medium] a bug") == 10
    assert report.count("- Source: model") == 10
    # Both commits sit straight on master here: 2 master findings + 1 locked check added + 1 changed, none cut.
    assert report.count("- Source: fixed check") == 4


def test_prompt_asks_for_concrete_findings_only(nr):
    prompt = nr.system_prompt([])
    for words in ("line number", "No generic advice", f"At most {nr.MAX_FINDINGS_PER_CALL} findings"):
        assert words in prompt


def test_diff_lines_carry_their_new_line_number(nr):
    diff = "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -5,2 +7,3 @@\n keep\n-gone\n+new\n+newer\n"
    numbered = nr.number_lines(diff).splitlines()
    assert numbered[4:] == ["    7  keep", "      -gone", "    8 +new", "    9 +newer"]


# --- rejected findings are read back -------------------------------------------------


def test_rejected_model_findings_are_read_back(nr):
    nightly = nr.test_repo / "runs" / "nightly"
    nightly.mkdir(parents=True)
    (nightly / "2026-12-02.md").write_text(
        "# Nightly review\n\n## Findings\n\n"
        "### 1. [high] Loop never ends — feat/x: `a.py` line 3\n\n- User: rejected: it has a deadline\n\n"
        "### 2. [high] Real bug — feat/x: `a.py` line 9\n\n- User: _pending_\n\n"
        "### 3. [high] Locked check changed — `checks/locked/t.py`\n\n- User: rejected: approved\n",
        encoding="utf-8",
        newline="\n",
    )
    assert nr.rejected_findings() == {"a.py": ["Loop never ends"], "checks/locked/t.py": ["Locked check changed"]}
