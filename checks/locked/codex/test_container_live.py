import os
import shlex
import subprocess
from pathlib import Path
from textwrap import dedent

import pytest

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml"), "exec", "-T", "codex"]
SANDBOX = ["codex", "sandbox", "--include-managed-config", "-P", ":workspace", "--"]
PYTHON = "/opt/checks/bin/python"
pytestmark = pytest.mark.integration


@pytest.fixture(scope="module", autouse=True)
def codex_container():
    """Skip when the container can't be reached; ARGUS_REQUIRE_LIVE=1 (a wanted live run) fails instead."""
    try:
        probe = subprocess.run([*COMPOSE, "true"], capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        reason = f"Docker is not reachable: {type(error).__name__}"
    else:
        if probe.returncode == 0:
            return
        reason = f"codex container not reachable: {probe.stderr.strip()[-200:]}"
    if os.environ.get("ARGUS_REQUIRE_LIVE") == "1":
        pytest.fail(reason)
    pytest.skip(reason)


def run_in_codex(*args):
    result = subprocess.run([*COMPOSE, *args], capture_output=True, text=True, timeout=60, check=False)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip()


def test_ruff_runs_in_codex_sandbox():
    assert run_in_codex(*SANDBOX, "/opt/checks/bin/ruff", "--version").splitlines()[-1].startswith("ruff ")


def test_pytest_runs_one_test_in_codex_sandbox():
    pytest_command = shlex.join([PYTHON, "-m", "pytest", "-q", "-c", "/dev/null", "-p", "no:cacheprovider"])
    probe = (
        "directory=$(mktemp -d)\n"
        """trap 'rm -rf "$directory"' EXIT\n"""
        'printf "def test_smoke():\\n    assert 2 + 2 == 4\\n" > "$directory/test_smoke.py"\n'
        f'{pytest_command} "$directory/test_smoke.py"'
    )
    assert run_in_codex(*SANDBOX, "sh", "-ec", probe).splitlines()[-1].startswith("1 passed in ")


def test_checks_python_has_no_network_in_codex_sandbox():
    probe = dedent(
        """\
        import socket
        try:
            with socket.create_connection(("1.1.1.1", 443), timeout=3):
                raise SystemExit("Internet connection succeeded.")
        except OSError:
            print("NET-BLOCKED")
        """
    )
    assert run_in_codex(*SANDBOX, PYTHON, "-c", probe).splitlines()[-1] == "NET-BLOCKED"


def test_checks_venv_is_root_owned_and_agent_cannot_write():
    assert run_in_codex("id", "-un") == "agent"
    assert run_in_codex("stat", "-c", "%u", "/opt/checks") == "0"
    assert run_in_codex("sh", "-c", "test -w /opt/checks && echo writable || echo read-only") == "read-only"
