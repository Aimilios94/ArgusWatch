import datetime as dt
import io
import os
import signal
import subprocess
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, call

import pytest

from scripts import nightly_review as nightly


def test_taskkill_targets_tree():
    assert nightly.taskkill_command(123) == ["taskkill", "/T", "/F", "/PID", "123"]


@pytest.mark.parametrize("drain_times_out", [False, True])
def test_timeout_kills_tree_and_removes_checkout(tmp_path, monkeypatch, drain_times_out):
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        tar.addfile(tarfile.TarInfo("pyproject.toml"))
    monkeypatch.setattr(nightly, "git", lambda *args, **kwargs: archive.getvalue())
    checkouts = tmp_path / "checkouts"
    checkouts.mkdir()
    monkeypatch.setattr(nightly.tempfile, "tempdir", str(checkouts))
    reports = tmp_path / "reports"

    proc = Mock(pid=123)
    drain = subprocess.TimeoutExpired("uv", nightly.KILL_TIMEOUT_S) if drain_times_out else (b"", b"")
    proc.communicate.side_effect = [subprocess.TimeoutExpired("uv", nightly.TEST_TIMEOUT_S), drain]
    popen = Mock(return_value=proc)
    monkeypatch.setattr(subprocess, "Popen", popen)
    kill = Mock()
    if os.name == "nt":
        monkeypatch.setattr(subprocess, "run", kill)
    else:
        monkeypatch.setattr(os, "killpg", kill)

    review = nightly.Review(dt.date(2026, 12, 6), branches={"topic": []}, out_dir=reports)
    nightly.run_tests(review)

    if os.name == "nt":
        assert popen.call_args.kwargs["creationflags"] == subprocess.CREATE_NEW_PROCESS_GROUP
        kill.assert_called_once_with(nightly.taskkill_command(123), check=True, timeout=nightly.KILL_TIMEOUT_S)
    else:
        assert popen.call_args.kwargs["start_new_session"] is True
        kill.assert_called_once_with(123, signal.SIGKILL)
    assert [call.kwargs["timeout"] for call in proc.communicate.call_args_list] == [
        nightly.TEST_TIMEOUT_S,
        nightly.KILL_TIMEOUT_S,
    ]
    reason = f"timed out after {nightly.TEST_TIMEOUT_S // 60} min"
    assert review.tests == [("topic", reason)]
    assert len(review.findings) == 1
    assert review.findings[0].title == "Tests could not run"
    assert reason in review.findings[0].why
    assert list(checkouts.iterdir()) == []
    assert (reports / "tests_timeout.log").read_bytes() == (
        b"Tests timed out on `topic`. `tests_timeout.log`. No test output was captured.\n\nstdout\n\n\nstderr\n\n"
    )


@pytest.mark.parametrize(("platform", "os_name"), [("linux", "posix"), ("win32", "nt")])
def test_second_timeout_polls_and_handles_drain_pipes(tmp_path, monkeypatch, platform, os_name):
    command = ["uv"]
    initial_timeout = subprocess.TimeoutExpired(command, nightly.TEST_TIMEOUT_S)
    drain_timeout = subprocess.TimeoutExpired(command, nightly.KILL_TIMEOUT_S)
    proc = Mock()
    proc.communicate.side_effect = [initial_timeout, drain_timeout]
    popen = Mock(return_value=proc)
    monkeypatch.setattr(subprocess, "Popen", popen)
    monkeypatch.setattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200, raising=False)
    monkeypatch.setattr(nightly, "kill_process_tree", Mock())

    # Keep the simulated platform local to nightly_review so pytest can use the host paths.
    monkeypatch.setattr(nightly, "os", SimpleNamespace(name=os_name))
    monkeypatch.setattr(nightly, "sys", SimpleNamespace(platform=platform))
    with pytest.raises(subprocess.TimeoutExpired) as caught:
        nightly.run_with_tree_timeout(command, tmp_path, nightly.TEST_TIMEOUT_S)

    # The helper propagates the drain deadline. run_tests renders it as the timeout report.
    assert caught.value is drain_timeout
    if os_name == "nt":
        close_calls = []
        assert popen.call_args.kwargs["creationflags"] == subprocess.CREATE_NEW_PROCESS_GROUP
        assert "start_new_session" not in popen.call_args.kwargs
    else:
        close_calls = [call.stdout.close(), call.stderr.close()]
        assert popen.call_args.kwargs["start_new_session"] is True
        assert "creationflags" not in popen.call_args.kwargs
    assert proc.mock_calls == [
        call.communicate(timeout=nightly.TEST_TIMEOUT_S),
        call.communicate(timeout=nightly.KILL_TIMEOUT_S),
        *close_calls,
        call.poll(),
    ]


@pytest.mark.skipif(sys.platform != "win32", reason="Windows process group")
def test_windows_starts_new_process_group(tmp_path, monkeypatch):
    proc = Mock(returncode=0)
    proc.communicate.return_value = (b"", b"")
    popen = Mock(return_value=proc)
    monkeypatch.setattr(subprocess, "Popen", popen)

    nightly.run_with_tree_timeout(["uv"], tmp_path, timeout=1)

    assert popen.call_args.kwargs["creationflags"] == subprocess.CREATE_NEW_PROCESS_GROUP
    assert "start_new_session" not in popen.call_args.kwargs


def test_windows_launcher_caps_runtime_and_kills_process_tree():
    launcher = Path(nightly.__file__).with_suffix(".cmd")
    with launcher.open(encoding="ascii", newline="") as file:
        script = file.read()

    assert "$p.WaitForExit(7200000)" in script  # PowerShell takes milliseconds.
    assert "taskkill.exe /T /F /PID $p.Id" in script


def test_hanging_grandchild_releases_output_pipe(tmp_path):
    # Both processes hold stdout open. The drain can finish only when both exit.
    child = "import time; print('ready', flush=True); time.sleep(30)"
    parent = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {child!r}])"
    with pytest.raises(subprocess.TimeoutExpired) as caught:
        nightly.run_with_tree_timeout([sys.executable, "-c", parent], tmp_path, timeout=2)
    assert caught.value.timeout == 2  # The initial deadline expired, the drain succeeded.
    assert caught.value.output.splitlines() == [b"ready"]


def test_per_branch_deadline_is_600_seconds():
    assert nightly.TEST_TIMEOUT_S == 600


def test_drain_timeout_without_stdout_keeps_initial_stdout(tmp_path, monkeypatch):
    command = ["uv"]
    proc = Mock()
    proc.communicate.side_effect = [
        subprocess.TimeoutExpired(command, 600, output=b"test_a.py::test_hang "),
        subprocess.TimeoutExpired(command, 5),
    ]
    monkeypatch.setattr(subprocess, "Popen", Mock(return_value=proc))
    monkeypatch.setattr(nightly, "kill_process_tree", Mock())

    with pytest.raises(subprocess.TimeoutExpired) as caught:
        nightly.run_with_tree_timeout(command, tmp_path, 600)

    assert caught.value.stdout == b"test_a.py::test_hang "


def test_single_colon_python_location_is_not_a_test_start(tmp_path):
    review = nightly.Review(dt.date(2026, 12, 6), branches={"topic": []}, out_dir=tmp_path)
    warning = b"tests/test_demo.py:42: RuntimeWarning: fixture still starting"
    expired = subprocess.TimeoutExpired(["uv"], 600, output=warning + b"\n")

    nightly.log_test_timeout(review, "topic", expired)

    note = "Tests timed out on `topic`. `tests_timeout.log`. No test start line was captured."
    assert review.notes == [note]
    log_lines = (tmp_path / "tests_timeout.log").read_bytes().splitlines()
    assert log_lines[0] == note.encode()
    assert warning in log_lines
