"""vibe's key (3 Dec): in the worker no OS keyring exists, so the key lives in ~/.vibe/.env on
the cli-auth volume, readable only by the agent user.

Run after writing the key once: `uv run pytest -m login`. Recreates the worker once. Reads only
the file's mode and a line count, never its content.
"""

import subprocess
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.login

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]
KEY_FILE = "$HOME/.vibe/.env"


def run(args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def ok(script: str) -> str:
    r = run([*COMPOSE, "exec", "-T", "worker", "sh", "-c", script])
    assert r.returncode == 0, f"exit {r.returncode}: {r.stderr.strip()[-300:]}"
    return r.stdout.strip()


def wait_healthy(seconds: int = 120) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        cid = run([*COMPOSE, "ps", "-q", "worker"]).stdout.strip()
        if cid and run(["docker", "inspect", "-f", "{{.State.Health.Status}}", cid]).stdout.strip() == "healthy":
            return
        time.sleep(2)
    pytest.fail(f"worker not healthy after {seconds}s")


def key_file_state() -> list[str]:
    # File mode, and how many non-empty MISTRAL_API_KEY lines it has: never the value.
    return ok(f'stat -c %a {KEY_FILE} && grep -c "^MISTRAL_API_KEY=." {KEY_FILE} || true').split()


def test_vibe_key_file_is_private_and_survives_a_recreate():
    wait_healthy()
    assert key_file_state() == ["600", "1"], "write the key once into ~/.vibe/.env (mode 600, one line)"
    assert run([*COMPOSE, "up", "-d", "--force-recreate", "worker"]).returncode == 0
    wait_healthy()
    assert key_file_state() == ["600", "1"], "the vibe key did not survive recreating the worker"
