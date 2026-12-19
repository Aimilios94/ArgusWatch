import datetime as dt
import hashlib
import json
import os
import sys
import traceback
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest

from scripts import nightly_review as nightly

MASTER = "github/master"
DAY = "2026-12-19"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    (tmp_path / "gitconfig").write_bytes(b"")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.invalid")
    root = tmp_path / "repo"
    root.mkdir()
    monkeypatch.setattr(nightly, "REPO", root)
    nightly.git("init", "-q", "-b", "fixture")
    nightly.git("symbolic-ref", "HEAD", "refs/remotes/github/master")
    return root


def commit(repo, monkeypatch, path, stamp):
    (repo / path).write_text(stamp + "\n", encoding="utf-8", newline="\n")
    with monkeypatch.context() as patch:
        patch.setenv("GIT_AUTHOR_DATE", stamp)
        patch.setenv("GIT_COMMITTER_DATE", stamp)
        nightly.git("add", path)
        nightly.git("commit", "-q", "-m", path)
    return nightly.git("rev-parse", "HEAD").strip()


def run(monkeypatch, out, *options, day=DAY):
    monkeypatch.setattr(sys, "argv", ["nightly_review.py", "--out-dir", str(out), "--date", day, *options])
    return nightly.main()


def read(path):
    return json.loads(path.read_bytes())


def fake_inputs(monkeypatch, diffs):
    monkeypatch.setattr(nightly, "ollama_up", lambda: True)
    monkeypatch.setattr(nightly, "collect_git", lambda *_: None)
    monkeypatch.setattr(nightly, "collect_diffs", lambda *_: diffs)
    for name in ("collect_summaries", "check_master", "check_locked", "check_secrets", "check_map"):
        monkeypatch.setattr(nightly, name, Mock())


@pytest.mark.parametrize("outcome", ["passed", "failed", "timeout", "crash"])
def test_full_default_model_budget_begins_after_master_tests(monkeypatch, tmp_path, outcome):
    fake_inputs(monkeypatch, [(MASTER, f"{i}.py", "new") for i in range(3)])
    clock = SimpleNamespace(now=10)
    calls = []
    monkeypatch.setattr(nightly, "time", SimpleNamespace(monotonic=lambda: clock.now))

    def tests(review):
        clock.now += 3_000
        if outcome == "crash":
            raise OSError("test runner crashed")
        result = {"passed": "passed: ok", "failed": "FAILED (exit 1): failures", "timeout": "timed out after 20 min"}
        review.tests.append((MASTER, result[outcome]))

    def ask(path, *_):
        calls.append(path)
        clock.now += 1_200
        return []

    monkeypatch.setattr(nightly, "run_tests", tests)
    monkeypatch.setattr(nightly, "ask_model", ask)

    assert run(monkeypatch, tmp_path) == 0
    assert calls == ["0.py", "1.py"]
    assert "(2 of 3 diff parts reviewed; 1 skipped: 1 time budget used up;" in (tmp_path / f"{DAY}.md").read_text(
        encoding="utf-8"
    )
    assert read(tmp_path / "coverage-history.json")[0]["tests_finished"] == (outcome in ("passed", "failed"))


def test_journal_survives_kills_and_resumes_after_head_moves(repo, monkeypatch, tmp_path):
    base = commit(repo, monkeypatch, "base.py", "2026-12-18T00:00:00+00:00")
    commit(repo, monkeypatch, "a.py", "2026-12-19T01:00:00+00:00")
    commit(repo, monkeypatch, "b.py", "2026-12-19T02:00:00+00:00")
    out = tmp_path / "nightly"
    out.mkdir()
    state, parts, journal = (out / name for name in ("state.json", "parts.json", "parts-journal.txt"))
    state.write_bytes(json.dumps({MASTER: base}).encode())
    parts.write_bytes(b"[]")
    before = state.read_bytes(), parts.read_bytes()
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    monkeypatch.setattr(nightly, "ollama_up", lambda: True)
    completed = set()
    synced = []
    fsync = os.fsync

    def observe_sync(fd):
        synced.append(journal.read_bytes().splitlines()[-1])
        fsync(fd)

    def answer(path, branch, chunk, *_):
        del branch
        completed.add(hashlib.sha256(f"{path}\0{chunk}".encode()).hexdigest())
        return []

    def interrupted(path, *args):
        if path != "a.py":
            raise SystemExit(137)
        return answer(path, *args)

    monkeypatch.setattr(nightly, "ask_model", interrupted)
    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", observe_sync)
        with pytest.raises(SystemExit) as stopped:
            run(patch, out)
    assert stopped.value.code == 137
    assert (state.read_bytes(), parts.read_bytes()) == before
    assert journal.read_bytes().splitlines() == [next(iter(completed)).encode()]
    assert synced == [next(iter(completed)).encode()]

    with journal.open("ab") as stream:
        stream.write(b"ff00")  # simulate a torn record on disk
    tip = commit(repo, monkeypatch, "c.py", "2026-12-20T01:00:00+00:00")
    resumed = []

    def interrupted_again(path, *args):
        resumed.append(path)
        if path == "c.py":
            raise SystemExit(137)
        return answer(path, *args)

    monkeypatch.setattr(nightly, "ask_model", interrupted_again)
    with pytest.raises(SystemExit):
        run(monkeypatch, out, day="2026-12-20")
    assert resumed == ["b.py", "c.py"]
    assert (state.read_bytes(), parts.read_bytes()) == before
    assert set(journal.read_bytes().splitlines()) == {b"ff00", *(part.encode() for part in completed)}
    resumed.clear()

    def resumed_answer(path, *args):
        resumed.append(path)
        return answer(path, *args)

    monkeypatch.setattr(nightly, "ask_model", resumed_answer)
    assert run(monkeypatch, out, day="2026-12-20") == 0
    assert resumed == ["c.py"]
    assert len(completed) == 3
    assert read(parts) == sorted(completed)
    assert read(state) == {MASTER: tip}
    assert not journal.exists()
    assert "Diff parts reviewed on earlier nights and not repeated: 2." in (out / "2026-12-20.md").read_text(
        encoding="utf-8"
    )


def test_render_crash_keeps_snapshots_and_journals_completed_part(monkeypatch, tmp_path):
    fake_inputs(monkeypatch, [(MASTER, "a.py", "new")])
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    monkeypatch.setattr(nightly, "ask_model", lambda *_: [])
    monkeypatch.setattr(nightly, "render", Mock(side_effect=RuntimeError))
    state, parts = tmp_path / "state.json", tmp_path / "parts.json"
    state.write_bytes(b'{"github/master": "previous"}')
    parts.write_bytes(b"[]")
    before = state.read_bytes(), parts.read_bytes()

    assert run(monkeypatch, tmp_path) == 0
    assert (state.read_bytes(), parts.read_bytes()) == before
    assert (tmp_path / "parts-journal.txt").read_bytes() == hashlib.sha256(b"a.py\0new").hexdigest().encode() + b"\n"
    assert read(tmp_path / "coverage-history.json")[0]["coverage"] == "partial"
    report = (tmp_path / f"{DAY}.md").read_text(encoding="utf-8")
    assert report.split("## Result\n\n", 1)[1].splitlines()[:2] == [
        "The review crashed; nothing was changed.",
        "Coverage: partial (review crashed)",
    ]
    assert report.count("Coverage:") == 1


def crash_report(monkeypatch, out, message):
    fake_inputs(monkeypatch, [])
    monkeypatch.setattr(nightly, "run_tests", lambda _: None)

    def broken_render(*_):
        raise RuntimeError(message)

    monkeypatch.setattr(nightly, "render", broken_render)
    assert run(monkeypatch, out, "--no-model") == 0
    return (out / f"{DAY}.md").read_text(encoding="utf-8")


def test_crash_report_ends_with_the_traceback(monkeypatch, tmp_path):
    report = crash_report(monkeypatch, tmp_path, "forced crash for the report")
    assert "\n```\nTraceback (most recent call last):\n" in report
    assert "in broken_render\n" in report
    assert report.endswith("RuntimeError: forced crash for the report\n```\n")
    assert report.count("Coverage:") == 1


def test_crash_report_redacts_environment_secrets_and_home(monkeypatch, tmp_path):
    token = uuid4().hex
    password = uuid4().hex[:6]
    home = tmp_path / "fake-home"
    monkeypatch.setenv("FAKE_API_TOKEN", token)
    monkeypatch.setenv("fake_password_value", password)
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))

    report = crash_report(monkeypatch, tmp_path, f"token={token}, password={password}, home={home}")
    assert token not in report
    assert password not in report
    assert str(home) not in report
    assert "Traceback (most recent call last):" in report
    assert report.endswith("RuntimeError: token=[redacted], password=[redacted], home=~\n```\n")


@pytest.mark.parametrize("line_count", [60, 61])
def test_crash_traceback_retains_at_most_sixty_lines(monkeypatch, tmp_path, line_count):
    lines = [f"trace line {i}" for i in range(line_count)]
    monkeypatch.setattr(traceback, "format_exc", lambda: "\n".join(lines) + "\n")

    report = crash_report(monkeypatch, tmp_path, "forced crash")
    assert report.partition("\n```\n")[2].removesuffix("\n```\n").splitlines() == lines[line_count - 60 :]
    assert report.endswith("\n```\n")


@pytest.mark.parametrize("char_count", [8000, 8001])
def test_crash_traceback_retains_at_most_eight_thousand_characters(monkeypatch, tmp_path, char_count):
    trace = "A" + "x" * (char_count - 2) + "Z"
    monkeypatch.setattr(traceback, "format_exc", lambda: trace + "\n")

    report = crash_report(monkeypatch, tmp_path, "forced crash")
    assert report.partition("\n```\n")[2].removesuffix("\n```\n") == trace[char_count - 8000 :]
    assert report.endswith("\n```\n")


def test_snapshot_staging_failure_keeps_both_old_snapshots(monkeypatch, tmp_path):
    fake_inputs(monkeypatch, [(MASTER, "a.py", "new")])
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    monkeypatch.setattr(nightly, "ask_model", lambda *_: [])
    state, parts = tmp_path / "state.json", tmp_path / "parts.json"
    state.write_bytes(b'{"github/master": "previous"}')
    parts.write_bytes(b"[]")
    before = state.read_bytes(), parts.read_bytes()
    stage = nightly.stage_json

    def fail_state(path, data):
        if path.name == "state.json":
            raise OSError("could not stage cursor")
        stage(path, data)

    monkeypatch.setattr(nightly, "stage_json", fail_state)
    with pytest.raises(OSError, match="could not stage cursor"):
        run(monkeypatch, tmp_path)
    assert (state.read_bytes(), parts.read_bytes()) == before
    assert (tmp_path / "parts-journal.txt").read_bytes() == hashlib.sha256(b"a.py\0new").hexdigest().encode() + b"\n"


def test_no_model_leaves_existing_journal_alone(monkeypatch, tmp_path):
    fake_inputs(monkeypatch, [(MASTER, "a.py", "new"), (MASTER, "b.py", "open")])
    monkeypatch.setattr(nightly, "run_tests", lambda r: None)
    monkeypatch.setattr(nightly, "ollama_up", Mock(side_effect=AssertionError))
    journal = tmp_path / "parts-journal.txt"
    saved = hashlib.sha256(b"a.py\0new").hexdigest().encode() + b"\n"
    journal.write_bytes(saved)

    assert run(monkeypatch, tmp_path, "--no-model") == 0
    nightly.ollama_up.assert_not_called()
    assert journal.read_bytes() == saved
    assert not (tmp_path / "state.json").exists()
    assert not (tmp_path / "parts.json").exists()
    report = (tmp_path / f"{DAY}.md").read_text(encoding="utf-8")
    assert "Coverage: partial (0 of 1 diff parts reviewed;" in report
    assert "b.py (part 1 of 1), model review disabled" in report


def test_reset_uses_first_parent_before_utc_cutoff_and_refuses_a_second_time(repo, monkeypatch, tmp_path, capsys):
    old = commit(repo, monkeypatch, "old.py", "2026-12-17T00:00:00+00:00")
    baseline = commit(repo, monkeypatch, "baseline.py", "2026-12-18T23:59:59+00:00")
    boundary = commit(repo, monkeypatch, "boundary.py", "2026-12-19T00:00:00+00:00")
    nightly.git("checkout", "-q", "-b", "feat/rebased")
    rebased = commit(repo, monkeypatch, "rebased.py", "2026-12-18T23:59:59+00:00")
    nightly.git("checkout", "-q", "--detach", boundary)
    nightly.git("symbolic-ref", "HEAD", "refs/remotes/github/master")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-12-19T02:00:00+00:00")
    nightly.git("merge", "-q", "--no-ff", "-m", "merge branch", "feat/rebased")
    retired = commit(repo, monkeypatch, "new.py", "2026-12-19T03:00:00+00:00")
    assert rebased != baseline
    out = tmp_path / "nightly"
    out.mkdir()
    state, backup = out / "state.json", out / "state.before-reset.json"
    state.write_bytes(json.dumps({"master": old}).encode())
    # A report produced earlier on the reset date must not suppress the reset note.
    (out / "coverage-history.json").write_bytes(json.dumps([{"date": DAY, "coverage": "partial"}]).encode())

    assert run(monkeypatch, out, "--reset-baseline") == 0
    assert read(state) == {MASTER: baseline, "feat/rebased": baseline}
    assert read(backup) == {
        "state": {"master": old},
        "date": DAY,
        "baseline_state": {MASTER: baseline, "feat/rebased": baseline},
        "skipped_commits": 1,
        "skipped_range": {"through": baseline, "excluding": [old]},
    }
    assert not list(out.glob("*.md"))
    before = backup.read_bytes(), state.read_bytes()
    assert run(monkeypatch, out, "--reset-baseline") == 1
    assert "Baseline reset refused: state.before-reset.json already exists." in capsys.readouterr().out
    assert (backup.read_bytes(), state.read_bytes()) == before

    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    monkeypatch.setattr(nightly, "ollama_up", lambda: True)
    ask = Mock(return_value=[])
    monkeypatch.setattr(nightly, "ask_model", ask)
    assert run(monkeypatch, out, day="2026-12-20") == 0
    assert read(state) == {MASTER: retired, "feat/rebased": rebased}
    assert {call.args[0] for call in ask.call_args_list} == {"boundary.py", "rebased.py", "new.py"}
    report = (out / "2026-12-20.md").read_text(encoding="utf-8")
    assert (
        f"Baseline reset: 1 commit was not reviewed through {baseline} (excluding ancestors of prior cursors: {old})."
        in report
    )
    assert run(monkeypatch, out, day="2026-12-21") == 0
    assert "Baseline reset:" not in (out / "2026-12-21.md").read_text(encoding="utf-8")


def test_interrupted_reset_uses_saved_baseline_on_next_night(repo, monkeypatch, tmp_path):
    old = commit(repo, monkeypatch, "old.py", "2026-12-17T00:00:00+00:00")
    commit(repo, monkeypatch, "baseline.py", "2026-12-18T23:59:59+00:00")
    tip = commit(repo, monkeypatch, "new.py", "2026-12-19T00:00:00+00:00")
    out = tmp_path / "nightly"
    out.mkdir()
    state = out / "state.json"
    state.write_bytes(json.dumps({MASTER: old}).encode())
    save = nightly.save_json

    def stop_after_backup(path, data, **kwargs):
        if path == state:
            raise OSError("interrupted reset")
        save(path, data, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(nightly, "save_json", stop_after_backup)
        assert run(patch, out, "--reset-baseline") == 1
    assert read(state) == {MASTER: old}
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    monkeypatch.setattr(nightly, "ollama_up", lambda: True)
    ask = Mock(return_value=[])
    monkeypatch.setattr(nightly, "ask_model", ask)
    assert run(monkeypatch, out, day="2026-12-20") == 0
    assert [call.args[0] for call in ask.call_args_list] == ["new.py"]
    assert read(state) == {MASTER: tip}


@pytest.mark.parametrize(("total", "remaining"), [(525, 521), (526, 522)])
def test_reports_live_rate_and_all_open_parts(monkeypatch, tmp_path, total, remaining):
    fake_inputs(monkeypatch, [(MASTER, f"{i}.py", "new") for i in range(total)])
    oldest = "f" * 40
    newest = "a" * 40

    def collect(review, state):
        review.branches[MASTER] = [oldest, newest]
        review.tips[MASTER] = newest
        review.commit_times.update({oldest: 1, newest: 2})

    monkeypatch.setattr(nightly, "collect_git", collect)
    monkeypatch.setattr(nightly, "git", lambda *_: newest)
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(nightly, "time", SimpleNamespace(monotonic=lambda: clock.now))

    def ask(*_):
        clock.now += 601
        return []

    monkeypatch.setattr(nightly, "ask_model", ask)

    assert run(monkeypatch, tmp_path) == 0
    report = (tmp_path / f"{DAY}.md").read_text(encoding="utf-8")
    assert f"Coverage: partial (4 of {total} diff parts reviewed;" in report.splitlines()[7]
    assert f"- Commits unreviewed: 2 since `{oldest}`" in report
    assert "- Average seconds per part this night: 601.00" in report
    assert f"- Estimated nights for {remaining} open parts: 131" in report
    assert report.count("  - skipped:") == remaining
    assert read(tmp_path / "coverage-history.json") == [
        {
            "date": DAY,
            "parts_reviewed": 4,
            "parts_skipped": remaining,
            "tests_finished": True,
            "oldest_unreviewed_sha": oldest,
            "coverage": "partial",
        }
    ]


def test_oldest_open_diff_goes_first_across_branches(repo, monkeypatch, tmp_path):
    base = commit(repo, monkeypatch, "base.py", "2026-12-18T00:00:00+00:00")
    nightly.git("checkout", "-q", "-b", "feat/early")
    commit(repo, monkeypatch, "z.md", "2026-12-19T01:00:00+00:00")
    commit(repo, monkeypatch, "a.py", "2026-12-19T02:00:00+00:00")
    nightly.git("checkout", "-q", "--detach", base)
    nightly.git("symbolic-ref", "HEAD", "refs/remotes/github/master")
    commit(repo, monkeypatch, "master.py", "2026-12-19T03:00:00+00:00")
    (tmp_path / "state.json").write_bytes(json.dumps({MASTER: base}).encode())
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    monkeypatch.setattr(nightly, "ollama_up", lambda: True)
    ask = Mock(return_value=[])
    monkeypatch.setattr(nightly, "ask_model", ask)

    assert run(monkeypatch, tmp_path) == 0
    assert [call.args[0] for call in ask.call_args_list] == ["z.md", "a.py", "master.py"]


def test_rate_counts_time_spent_on_failed_attempts(monkeypatch, tmp_path):
    fake_inputs(monkeypatch, [(MASTER, f"{i}.py", "new") for i in range(3)])
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(nightly, "time", SimpleNamespace(monotonic=lambda: clock.now))

    def ask(path, *_):
        if path == "0.py":
            clock.now += 45
            raise TimeoutError
        clock.now += 20
        return []

    monkeypatch.setattr(nightly, "ask_model", ask)
    assert run(monkeypatch, tmp_path, "--max-minutes", "1") == 0
    report = (tmp_path / f"{DAY}.md").read_text(encoding="utf-8")
    assert "- Average seconds per part this night: 65.00" in report
    assert "- Estimated nights for 2 open parts: 3" in report


@pytest.mark.parametrize("prior_nights", [89, 90])
def test_history_keeps_90_nights_and_rerun_replaces_date(monkeypatch, tmp_path, prior_nights):
    fake_inputs(monkeypatch, [])
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "timed out after 20 min")))
    day = dt.date.fromisoformat(DAY)
    history = tmp_path / "coverage-history.json"
    days = [(day - dt.timedelta(days=i)).isoformat() for i in range(prior_nights, 0, -1)]
    history.write_bytes(json.dumps([{"date": date, "coverage": "partial"} for date in days]).encode())

    assert run(monkeypatch, tmp_path) == 0
    rows = read(history)
    assert [row["date"] for row in rows] == [*days[-89:], DAY]
    assert (tmp_path / f"{DAY}.md").read_text(encoding="utf-8").splitlines()[2] == "REPEATED PARTIAL"

    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "passed: ok")))
    assert run(monkeypatch, tmp_path) == 0
    rerun = read(history)
    assert [row["date"] for row in rerun] == [*days[-89:], DAY]
    assert rerun[-1]["coverage"] == "complete"
    assert "REPEATED PARTIAL" not in (tmp_path / f"{DAY}-2.md").read_text(encoding="utf-8")


def test_partial_history_requires_preceding_calendar_night(monkeypatch, tmp_path):
    fake_inputs(monkeypatch, [])
    monkeypatch.setattr(nightly, "run_tests", lambda r: r.tests.append((MASTER, "timed out after 20 min")))
    prior = [{"date": "2026-12-17", "coverage": "partial"}]
    (tmp_path / "coverage-history.json").write_bytes(json.dumps(prior).encode())

    assert run(monkeypatch, tmp_path) == 0
    assert "REPEATED PARTIAL" not in (tmp_path / f"{DAY}.md").read_text(encoding="utf-8")
    rows = read(tmp_path / "coverage-history.json")
    assert [row["date"] for row in rows] == ["2026-12-17", DAY]
    assert rows[-1]["coverage"] == "partial"
    assert run(monkeypatch, tmp_path) == 0
    assert "REPEATED PARTIAL" not in (tmp_path / f"{DAY}-2.md").read_text(encoding="utf-8")
