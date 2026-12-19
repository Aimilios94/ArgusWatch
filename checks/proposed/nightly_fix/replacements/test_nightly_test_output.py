import datetime as dt
import io
import subprocess
import sys
import tarfile
from unittest.mock import Mock

import pytest

from scripts import nightly_review as nightly


@pytest.fixture
def review(tmp_path, monkeypatch):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        tar.addfile(tarfile.TarInfo("pyproject.toml"))
    monkeypatch.setattr(nightly, "git", lambda *args, **kwargs: archive.getvalue())
    monkeypatch.setattr(nightly, "uv_exe", lambda: "uv")
    return nightly.Review(dt.date(2026, 12, 7), branches={"github/master": []}, out_dir=tmp_path / "out")


def test_pytest_command_and_report_summary(review, monkeypatch):
    run = Mock(return_value=subprocess.CompletedProcess([], 0, b"test_one.py::test_ok PASSED\n1 passed\n", b""))
    monkeypatch.setattr(nightly, "run_with_tree_timeout", run)

    nightly.run_tests(review)

    command, _, timeout = run.call_args.args
    assert command == ["uv", "run", "--python", "3.12", "pytest", "-v", "-o", "faulthandler_timeout=240"]
    assert timeout == 1200
    assert review.tests == [("github/master", "passed: 1 passed")]
    assert review.notes == []
    assert not (review.out_dir / "tests_timeout.log").exists()


def test_timeout_overwrites_log_with_both_tails_and_last_test(review, monkeypatch):
    review.out_dir.mkdir()
    log = review.out_dir / "tests_timeout.log"
    log.write_bytes(b"old timeout\n")
    stdout = b"old stdout\n" + b"a" * 10_000 + b"\ntest_a.py::test_ok PASSED\ntest_b.py::test_hang "
    stderr = b"old stderr\n" + b"\xff" * 10_001 + b"\r\nthread stack"
    run = Mock(side_effect=subprocess.TimeoutExpired([], 1200, output=stdout, stderr=stderr))
    monkeypatch.setattr(nightly, "run_with_tree_timeout", run)

    nightly.run_tests(review)

    assert review.tests == [("github/master", "timed out after 20 min")]
    assert review.notes == [
        "Tests timed out on `github/master`. `tests_timeout.log`. Last started test: test_b.py::test_hang"
    ]
    header, streams = log.read_bytes().split(b"\n\nstdout\n", 1)
    assert header.decode("utf-8") == review.notes[0]
    out, err = streams.removesuffix(b"\n").split(b"\n\nstderr\n")
    assert out.endswith(b"\ntest_a.py::test_ok PASSED\ntest_b.py::test_hang ")
    assert err.endswith("\ufffd\nthread stack".encode())
    assert len(out) + len(err) == 20_000
    assert b"\r" not in streams
    assert b"old" not in out + err


@pytest.mark.parametrize("blocked", [False, True])
def test_timeout_without_output_reports_even_if_write_fails(review, monkeypatch, blocked):
    if blocked:
        review.out_dir.mkdir()
        (review.out_dir / "tests_timeout.log").mkdir()
    monkeypatch.setattr(nightly, "run_with_tree_timeout", Mock(side_effect=subprocess.TimeoutExpired([], 1200)))

    nightly.run_tests(review)

    note = "Tests timed out on `github/master`. `tests_timeout.log`. No test output was captured."
    assert review.tests == [("github/master", "timed out after 20 min")]
    assert review.notes == [note + " Could not write the log." if blocked else note]
    if not blocked:
        assert (review.out_dir / "tests_timeout.log").read_bytes().splitlines()[0] == note.encode()


@pytest.mark.parametrize("drained_stderr", [None, b"later stack"])
def test_timeout_keeps_initial_output_when_drain_has_no_output(tmp_path, monkeypatch, drained_stderr):
    initial = subprocess.TimeoutExpired([], 1200, output=b"test_a.py::test_hang ", stderr=b"first stack")
    drain = subprocess.TimeoutExpired([], 5, stderr=drained_stderr)
    proc = Mock()
    proc.communicate.side_effect = [initial, drain]
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=proc))
    monkeypatch.setattr(nightly, "kill_process_tree", Mock())

    with pytest.raises(subprocess.TimeoutExpired) as caught:
        nightly.run_with_tree_timeout(["uv"], tmp_path, 1200)

    assert caught.value.stdout == b"test_a.py::test_hang "
    assert caught.value.stderr == (b"first stack" if drained_stderr is None else b"later stack")


def test_main_puts_timeout_log_beside_report(review, tmp_path, monkeypatch):
    out = review.out_dir
    monkeypatch.setattr(nightly, "REPO", tmp_path)
    monkeypatch.setattr(nightly, "collect_git", lambda r, state: r.branches.update(review.branches))
    monkeypatch.setattr(nightly, "collect_diffs", lambda _: [])
    for name in ("collect_summaries", "check_master", "check_locked", "check_secrets", "check_map"):
        monkeypatch.setattr(nightly, name, Mock())
    run = Mock(side_effect=subprocess.TimeoutExpired([], 1200, stderr=b"stack without test output"))
    monkeypatch.setattr(nightly, "run_with_tree_timeout", run)
    monkeypatch.setattr(sys, "argv", ["nightly_review.py", "--out-dir", str(out), "--date", "2026-12-07", "--no-model"])

    assert nightly.main() == 0

    report = (out / "2026-12-07.md").read_text(encoding="utf-8")
    note = "Tests timed out on `github/master`. `tests_timeout.log`. No test start line was captured."
    assert f"- Note: {note}\n" in report
    assert "| `github/master` | timed out after 20 min |" in report
    assert (out / "tests_timeout.log").read_bytes().startswith(note.encode() + b"\n")


def test_other_branches_never_get_a_test_run(review, monkeypatch):
    review.branches = {"feat/topic": [], "backup/topic": []}
    review.tips = {"github/master": "a" * 40, "feat/topic": "b" * 40, "backup/topic": "c" * 40}
    archive = Mock(wraps=nightly.git)
    run = Mock(return_value=subprocess.CompletedProcess([], 0, b"1 passed\n", b""))
    monkeypatch.setattr(nightly, "git", archive)
    monkeypatch.setattr(nightly, "run_with_tree_timeout", run)

    nightly.run_tests(review)

    archive.assert_called_once_with("archive", "--format=tar", "a" * 40, binary=True)
    run.assert_called_once()
    assert review.tests == [("github/master", "passed: 1 passed")]
