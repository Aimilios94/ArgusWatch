"""Worker policy for claude (3 Dec): a root-owned managed settings file turns the claude.ai
connectors off, allows only the app's MCP server and fixes the permission mode.

Against the running worker: `uv run pytest -m integration`. Only names and booleans reach the
asserts; no settings content is printed.
"""

import json
import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]
MANAGED = "/etc/claude-code/managed-settings.json"
ALLOWED_MCP = {"arguswatch"}  # only the app's own MCP server (none until week 2)


def ok(script: str, timeout: int = 180) -> str:
    r = subprocess.run(
        [*COMPOSE, "exec", "-T", "worker", "sh", "-c", script],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    assert r.returncode == 0, f"exit {r.returncode}: {r.stderr.strip()[-300:]}"
    return r.stdout.strip()


def test_managed_settings_are_root_owned_and_read_only_for_agents():
    assert ok(f"stat -c %u {MANAGED}") == "0", "the managed settings file must belong to root"
    assert ok(f"test -w {MANAGED} && echo yes || echo no") == "no"
    assert ok("test -w /etc/claude-code && echo yes || echo no") == "no"


def test_managed_settings_lock_connectors_and_permission_modes():
    settings = json.loads(ok(f"cat {MANAGED}"))
    permissions = settings.get("permissions") or {}
    checks = {
        "claude.ai connectors off": settings.get("disableClaudeAiConnectors") is True,
        "only arguswatch allowed": [e.get("serverName") for e in settings.get("allowedMcpServers") or []]
        == ["arguswatch"],
        "managed allowlist only": settings.get("allowManagedMcpServersOnly") is True,
        "auto mode off": settings.get("disableAutoMode") == "disable",
        "default permission mode": permissions.get("defaultMode") == "default",
        "bypass mode off": permissions.get("disableBypassPermissionsMode") == "disable",
    }
    del settings, permissions  # only the booleans reach the assert
    failed = [name for name, passed in checks.items() if not passed]
    assert not failed, f"managed settings: {failed}"


def test_claude_ai_connectors_are_off_in_the_environment_too():
    assert ok("printenv ENABLE_CLAUDEAI_MCP_SERVERS") == "false"


def test_claude_loads_no_claude_ai_connectors():
    # What claude would really load, including servers that come from the claude.ai account.
    out = ok("claude mcp list 2>&1")
    names = {
        line.split(":", 1)[0].strip()
        for line in out.splitlines()
        if ":" in line and not line.rstrip().endswith("...") and not line.startswith("No MCP servers")
    }
    has_claude_ai = "claude.ai" in out
    del out  # only names and a boolean reach the asserts
    assert not has_claude_ai, "claude.ai connectors are loaded in the worker"
    assert names <= ALLOWED_MCP, f"unexpected MCP servers: {sorted(names - ALLOWED_MCP)}"
