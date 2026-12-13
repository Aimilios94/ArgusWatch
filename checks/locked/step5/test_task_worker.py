"""Exercise the Linux supervisor's decisions with portable fake process primitives."""

import ctypes
import io
import json
import os
import selectors
import signal
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts.launch_task import container_worker

TOKEN = "a" * 32
SESSION = "10000000-0000-4000-8000-000000000001"


@pytest.fixture
def kernel(tmp_path, monkeypatch):
    state = SimpleNamespace(
        elapsed=1.0, now=0, code=0, children=[], unowned=[], checked=[], reaped=False, calls=[], reads=[b""]
    )
    pipe = io.BytesIO()
    process = SimpleNamespace(pid=42, stdout=pipe)
    real_read = Path.read_bytes

    def read_path(path):
        if path.name == "children" and path.parent.name == "thread-self":
            return b" ".join(str(child).encode("ascii") for child in state.children + state.unowned)
        return real_read(path)

    def start(command, **kwargs):
        assert command == ["fake", "-"]
        assert kwargs["start_new_session"] is True
        return process

    def kill_group(pid, sig):
        assert pid == 42
        assert sig == 9
        assert not state.reaped
        state.calls.append(("killpg", pid))

    def wait(*, timeout):
        assert 0 < timeout <= 5
        state.reaped = True
        state.calls.append(("reap", 42))
        return state.code

    def waitpid(pid, flags):
        assert flags == os.WNOHANG
        if pid == -1:
            if not state.children:
                raise ChildProcessError
            return 0, 0
        state.checked.append(pid)
        if pid not in state.children:
            raise ChildProcessError
        if ("kill", pid) in state.calls:
            state.children.remove(pid)
            return pid, 9
        return 0, 0

    def clock():
        value = state.now
        state.now = state.elapsed
        return value

    class Selector:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def register(self, fd, events):
            assert fd == 55
            assert events == selectors.EVENT_READ

    monkeypatch.setattr(selectors, "DefaultSelector", Selector)
    monkeypatch.setattr(ctypes, "CDLL", lambda *_, **_kw: SimpleNamespace(prctl=lambda *a: 0))
    monkeypatch.setattr(signal, "signal", lambda *_: None)
    for name in ("SIGKILL", "SIGHUP"):
        monkeypatch.setattr(signal, name, 9 if name == "SIGKILL" else 1, raising=False)
    monkeypatch.setattr(subprocess, "Popen", start)
    monkeypatch.setattr(process, "wait", wait, raising=False)
    monkeypatch.setattr(pipe, "fileno", lambda: 55)
    monkeypatch.setattr(Path, "read_bytes", read_path)
    for name, value in {"P_PID": 1, "WEXITED": 4, "WNOHANG": 1, "WNOWAIT": 16}.items():
        monkeypatch.setattr(os, name, value, raising=False)
    monkeypatch.setattr(os, "waitid", lambda *_: object(), raising=False)
    monkeypatch.setattr(os, "set_blocking", lambda *_: None)
    monkeypatch.setattr(os, "killpg", kill_group, raising=False)
    monkeypatch.setattr(os, "waitpid", waitpid)
    monkeypatch.setattr(os, "kill", lambda pid, sig: state.calls.append(("kill", pid)))
    monkeypatch.setattr(os, "read", lambda *_: state.reads.pop(0))
    monkeypatch.setattr(time, "sleep", lambda *_: None)
    monkeypatch.setattr(time, "monotonic", clock)
    state.selector = Selector
    state.run = lambda: container_worker("run", TOKEN, "1000", "fake", "-", home=tmp_path)
    state.load = lambda: json.loads((tmp_path / f".arguswatch-task-{TOKEN}/receipt.json").read_bytes())
    return state


@pytest.mark.parametrize(("elapsed", "expected"), [(1.0, "exited"), (1.001, "timed out")])
def test_inner_deadline_kills_only_owned_processes_before_recording_exit(kernel, elapsed, expected):
    kernel.elapsed = elapsed
    kernel.code = -9 if expected == "timed out" else 0
    kernel.children = [73]
    kernel.unowned = [74]
    kernel.run()
    assert kernel.calls == [("killpg", 42), ("reap", 42), ("kill", 73)]
    assert 74 in kernel.checked
    result = kernel.load()
    assert result["status"] == expected
    assert result["exit"] == (-9 if expected == "timed out" else 0)
    assert not kernel.children


@pytest.mark.parametrize(
    ("failure", "paused"),
    [
        ({"type": "turn.failed", "error": {"codexErrorInfo": "usageLimitExceeded"}}, True),
        ({"type": "turn.failed", "error": {"message": "You’ve hit your usage limit. Try again later."}}, True),
        ({"type": "turn.failed", "error": {"message": "Too many requests."}}, False),
        ({"type": "item.completed", "item": {"text": "You’ve hit your usage limit."}}, False),
    ],
)
def test_quota_is_confirmed_only_from_terminal_turn_error(kernel, capsys, failure, paused):
    kernel.code = 1
    kernel.reads = [
        json.dumps({"type": "thread.started", "thread_id": SESSION}).encode("ascii")
        + b"\n"
        + json.dumps(failure).encode("ascii")
        + b"\n",
        b"",
    ]
    kernel.run()
    result = kernel.load()
    assert result["quota"] is paused
    assert result["session"] == SESSION
    assert result["elapsed_ms"] == 1000
    stdout = capsys.readouterr().out
    assert SESSION in stdout
    assert "usage limit" not in stdout


@pytest.mark.parametrize(("exit_at", "code"), [(5.25, 1), (5.25 + 2 / 1024, -9)], ids=["at-grace", "past-grace"])
def test_worker_gives_quota_exit_five_seconds_of_grace(kernel, monkeypatch, exit_at, code):
    kernel.elapsed = 0
    kernel.code = -9
    kernel.reads = [
        b'{"type":"thread.started","thread_id":"' + SESSION.encode("ascii") + b'"}\n'
        b'{"type":"turn.failed","error":{"codexErrorInfo":"usageLimitExceeded"}}\n',
        b"",
    ]
    # The quota event at 0.25s leaves the child active past the original 1s deadline.
    past_grace = 5.25 + 1 / 1024
    wakes = iter([(0.25, True), (1.001, False), (5.25, False), (past_grace, False), (5.25 + 2 / 1024, False)])

    def select(_self, _timeout):
        at, readable = next(wakes)
        kernel.now = kernel.elapsed = at
        return [(SimpleNamespace(fd=55), selectors.EVENT_READ)] if readable else []

    def waitid(*_):
        if kernel.now >= exit_at:
            kernel.code = 1
            return object()
        return None

    monkeypatch.setattr(kernel.selector, "select", select, raising=False)
    monkeypatch.setattr(os, "waitid", waitid)
    kernel.run()

    result = kernel.load()
    assert result["status"] == "exited"
    assert result["quota"] is True
    assert result["exit"] == code
    assert result["elapsed_ms"] == 250
    assert kernel.now == (5.25 if code == 1 else past_grace)


@pytest.mark.parametrize("extra", [0, 1])
def test_worker_output_line_limit(kernel, capsys, extra):
    event = b'{"type":"turn.started"}'
    line = event + b" " * (1_048_576 - len(event) + extra) + b"\n"
    kernel.reads = [line[i : i + 65536] for i in range(0, len(line), 65536)] + [b""]
    kernel.run()
    result = kernel.load()
    assert result["truncated"] == bool(extra)
    expected = ("turn started", "output truncated")[extra]
    assert json.loads(capsys.readouterr().out) == {"event": expected}


def test_inspection_seals_unstarted_token(kernel, capsys, tmp_path):
    container_worker("inspect", TOKEN, home=tmp_path)
    assert json.loads(capsys.readouterr().out) == {"status": "idle"}
    kernel.run()
    assert kernel.calls == []
    assert kernel.load() == {"status": "idle"}


def test_unresolved_service_cannot_reach_model_probe(monkeypatch, tmp_path):
    # A model RPC can only be sent to a concrete container ID.
    from scripts import launch_task

    def spawn(*_):
        pytest.fail("unresolved service reached Docker exec")

    monkeypatch.setattr(launch_task, "start_process", spawn)
    with pytest.raises(ValueError, match="The Codex container identity could not be verified."):
        launch_task.account_model(tmp_path, {}, "gpt-6.2-sol", "codex")
