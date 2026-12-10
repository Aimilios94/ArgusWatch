"""T2: the gate halves and the host checks end a hung step, kill its tree and say why."""

import inspect
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from scripts import gate, session_checks, tree_run


def alive(pid):
    if os.name == "nt":
        out = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True, check=False
        ).stdout
        return any(line.split('","')[1:2] == [str(pid)] for line in out.splitlines())
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        # A killed process nobody has reaped yet (a zombie) is dead, though kill(0) still finds it.
        state = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8").rpartition(")")[2].split()[0]
    except OSError:
        return True
    return state != "Z"


def test_tree_run_returns_like_subprocess_run():
    result = tree_run.run([sys.executable, "-c", "print('hi')"], capture_output=True, text=True, timeout=30)
    assert (result.returncode, result.stdout.strip()) == (0, "hi")
    failed = tree_run.run([sys.executable, "-c", "raise SystemExit(3)"], timeout=30)
    assert failed.returncode == 3
    with pytest.raises(subprocess.CalledProcessError):
        tree_run.run([sys.executable, "-c", "raise SystemExit(3)"], timeout=30, check=True)


def test_tree_run_kills_the_grandchild_and_keeps_the_partial_output(tmp_path):
    pidfile = tmp_path / "pid.txt"
    child = (
        "import subprocess, sys, time\n"
        f"p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
        f"open({str(pidfile)!r}, 'w').write(str(p.pid))\n"
        "print('started', flush=True)\n"
        "time.sleep(120)\n"
    )
    start = time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired) as caught:
        tree_run.run([sys.executable, "-c", child], capture_output=True, timeout=5)
    assert time.monotonic() - start < 30
    assert b"started" in (caught.value.output or b"")
    pid = int(pidfile.read_text())
    deadline = time.monotonic() + 10
    while alive(pid) and time.monotonic() < deadline:
        time.sleep(0.2)
    assert not alive(pid)


def test_timeouts_are_longer_than_a_healthy_half():
    # A healthy half takes about 3 to 4 minutes; the cut must leave a wide margin.
    assert gate.HALF_TIMEOUT_S >= 4 * 4 * 60 - 60
    assert session_checks.GATE_TIMEOUT_S >= 2 * gate.HALF_TIMEOUT_S


def test_windows_half_timeout_returns_124_with_partial_output(monkeypatch, tmp_path):
    def hang(*args, **kwargs):
        assert kwargs["timeout"] == gate.HALF_TIMEOUT_S
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"], output="test_a PASSED\n", stderr="")

    monkeypatch.setattr(gate.tree_run, "run", hang)
    text, code = gate.run_windows(tmp_path, tmp_path / "win.txt", [])
    assert code == gate.TIMEOUT_CODE
    assert "test_a PASSED" in text
    problems = gate.run_problems(text, code)
    assert problems[0] == f"timed out after {gate.HALF_TIMEOUT_S // 60} min; the process tree was killed"


def test_linux_half_timeout_removes_the_labelled_container(monkeypatch, tmp_path):
    calls, seen = [], {}
    monkeypatch.setattr(gate, "find_sh", lambda: "sh")

    def hang(command, **kwargs):
        seen["id"] = kwargs["env"]["ARGUS_GATE_ID"]
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    def docker(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, "abc123\n", "")

    monkeypatch.setattr(gate.tree_run, "run", hang)
    monkeypatch.setattr(gate.subprocess, "run", docker)
    text, code = gate.run_linux(tmp_path, tmp_path / "linux.txt", [])
    assert code == gate.TIMEOUT_CODE and text == ""
    assert len(seen["id"]) == 32
    assert ["docker", "ps", "-q", "--filter", f"label=arguswatch.gate={seen['id']}"] in calls
    assert ["docker", "rm", "-f", "abc123"] in calls


def test_find_sh_uses_path_then_git_for_windows(monkeypatch):
    monkeypatch.setattr(gate.shutil, "which", lambda name: "/usr/bin/sh")
    assert gate.find_sh() == "/usr/bin/sh"
    monkeypatch.setattr(gate.shutil, "which", lambda name: None)
    monkeypatch.setattr(Path, "is_file", lambda self: str(self).replace("\\", "/") == gate.GIT_BASH_SH[1])
    assert gate.find_sh() == gate.GIT_BASH_SH[1]
    monkeypatch.setattr(Path, "is_file", lambda self: False)
    with pytest.raises(FileNotFoundError):
        gate.find_sh()


def test_linux_script_labels_its_container():
    text = (Path(__file__).parents[3] / "scripts/linux_tests.sh").read_text(encoding="utf-8")
    assert '--label "arguswatch.gate=$GATE_ID"' in text
    assert 'GATE_ID="${ARGUS_GATE_ID:-$$-$(date +%s)}"' in text


def test_host_checks_use_the_tree_runner_by_default():
    default = inspect.signature(session_checks.main).parameters["runner"].default
    assert default is tree_run.run


@pytest.mark.parametrize("failure", [OSError("no docker"), subprocess.TimeoutExpired("docker", 20)])
def test_linux_timeout_handler_survives_a_broken_docker(monkeypatch, tmp_path, failure):
    monkeypatch.setattr(gate, "find_sh", lambda: "sh")

    def hang(command, **kwargs):
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    def broken(command, **kwargs):
        assert kwargs["timeout"] == gate.DOCKER_CLEANUP_TIMEOUT_S
        raise failure

    monkeypatch.setattr(gate.tree_run, "run", hang)
    monkeypatch.setattr(gate.subprocess, "run", broken)
    assert gate.run_linux(tmp_path, tmp_path / "linux.txt", []) == ("", gate.TIMEOUT_CODE)


def test_each_gate_run_gets_its_own_label(monkeypatch, tmp_path):
    ids = []
    monkeypatch.setattr(gate, "find_sh", lambda: "sh")

    def hang(command, **kwargs):
        ids.append(kwargs["env"]["ARGUS_GATE_ID"])
        raise subprocess.TimeoutExpired(command, kwargs["timeout"])

    monkeypatch.setattr(gate.tree_run, "run", hang)
    monkeypatch.setattr(gate.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
    gate.run_linux(tmp_path, tmp_path / "a.txt", [])
    gate.run_linux(tmp_path, tmp_path / "b.txt", [])
    assert len(set(ids)) == 2


def test_linux_half_receives_the_15_minute_deadline(monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "find_sh", lambda: "sh")

    def run(command, *, timeout, **kwargs):
        assert timeout == 900
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(gate.tree_run, "run", run)
    assert gate.run_linux(tmp_path, tmp_path / "linux.txt", []) == ("", 0)


def test_linux_timeout_docker_removal_receives_the_20_second_deadline(monkeypatch, tmp_path):
    monkeypatch.setattr(gate, "find_sh", lambda: "sh")

    def hang(command, *, timeout, **kwargs):
        raise subprocess.TimeoutExpired(command, timeout)

    calls = []

    def docker(command, *, timeout, **kwargs):
        calls.append((command[1], timeout))
        return subprocess.CompletedProcess(command, 0, "abc123\n", "")

    monkeypatch.setattr(gate.tree_run, "run", hang)
    monkeypatch.setattr(gate.subprocess, "run", docker)
    assert gate.run_linux(tmp_path, tmp_path / "linux.txt", []) == ("", gate.TIMEOUT_CODE)
    assert calls == [("ps", 20), ("rm", 20)]
