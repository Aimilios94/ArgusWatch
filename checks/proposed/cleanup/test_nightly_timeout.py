import datetime as dt
import io
import os
import signal
import subprocess
import sys
import tarfile
from unittest.mock import Mock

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
    monkeypatch.setattr(nightly.tempfile, "tempdir", str(tmp_path))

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

    review = nightly.Review(dt.date(2026, 12, 6), branches={"topic": []})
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
    assert review.tests == [("topic", f"timed out after {nightly.TEST_TIMEOUT_S // 60} min")]
    assert list(tmp_path.iterdir()) == []


def test_hanging_grandchild_releases_output_pipe(tmp_path):
    # Both processes hold stdout open. The drain can finish only when both exit.
    child = "import time; print('ready', flush=True); time.sleep(30)"
    parent = f"import subprocess, sys; subprocess.run([sys.executable, '-c', {child!r}])"
    with pytest.raises(subprocess.TimeoutExpired) as caught:
        nightly.run_with_tree_timeout([sys.executable, "-c", parent], tmp_path, timeout=2)
    assert caught.value.timeout == 2  # The initial deadline expired, the drain succeeded.
    assert caught.value.output.splitlines() == [b"ready"]
