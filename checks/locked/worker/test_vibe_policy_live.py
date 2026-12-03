"""vibe's approval policy in the worker (3 Dec): the entrypoint forces the safe default (`ask`),
turns the auto-approve (YOLO) policy off and keeps tool permissions on.

Against the running worker: `uv run pytest -m integration`. Only booleans reach the asserts.
"""

import subprocess
import tomllib
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]


def ok(script: str) -> str:
    r = subprocess.run(
        [*COMPOSE, "exec", "-T", "worker", "sh", "-c", script],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    assert r.returncode == 0, f"exit {r.returncode}: {r.stderr.strip()[-300:]}"
    return r.stdout


def test_vibe_defaults_to_asking_and_cannot_auto_approve():
    settings = tomllib.loads(ok("cat ~/.vibe/config.toml"))
    checks = {
        "default approval policy is ask": settings.get("default_approval_policy") == "ask",
        "auto-approve (YOLO) off": settings.get("enable_auto_approve") is False,
        "tool permissions not bypassed": settings.get("bypass_tool_permissions") is False,
    }
    del settings  # only the booleans reach the assert
    failed = [name for name, passed in checks.items() if not passed]
    assert not failed, f"vibe settings: {failed}"
