"""Week 1 "Done when": the CLIs log in once and keep their logins in cli-auth.

Run after the one-time logins: `uv run pytest -m login`. Recreates the worker once.
Only claude has a documented status command today; vibe and agy get their own proposed
tests once their login files are known at build time.
"""

import json
import subprocess
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.login

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]


def run(args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def wait_healthy(seconds: int = 120) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        cid = run([*COMPOSE, "ps", "-q", "worker"]).stdout.strip()
        if cid and run(["docker", "inspect", "-f", "{{.State.Health.Status}}", cid]).stdout.strip() == "healthy":
            return
        time.sleep(2)
    pytest.fail(f"worker not healthy after {seconds}s")


def claude_logged_in() -> bool:
    r = run([*COMPOSE, "exec", "-T", "worker", "claude", "auth", "status", "--json"])
    if r.returncode != 0:
        return False
    # The status JSON holds the account email: keep only the bool.
    return json.loads(r.stdout).get("loggedIn") is True


def test_claude_login_survives_recreating_the_container():
    wait_healthy()
    assert claude_logged_in(), "log in once: docker compose exec -it worker claude, then /login"
    assert run([*COMPOSE, "up", "-d", "--force-recreate", "worker"]).returncode == 0
    wait_healthy()
    assert claude_logged_in(), "the claude login did not survive recreating the worker"
