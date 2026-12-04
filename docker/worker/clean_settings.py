"""Rewrite the CLIs' settings on every worker start: no MCP servers, no telemetry, no updates.

Logins and other keys the CLIs keep are left alone; only the keys below are forced. The files
may hold tokens, so nothing here prints their content.
"""

import json
import tomllib
from pathlib import Path

import tomli_w  # installed in the image's system Python

HOME = Path.home()
CLAUDE_DIR = HOME / ".claude"  # CLAUDE_CONFIG_DIR
VIBE_CONFIG = HOME / ".vibe" / "config.toml"

CLAUDE_ENV = {
    "DISABLE_TELEMETRY": "1",
    "DISABLE_ERROR_REPORTING": "1",
    "DISABLE_AUTOUPDATER": "1",
}
VIBE_FORCED = {
    "enable_connectors": False,
    "enable_telemetry": False,
    "enable_update_checks": False,
    "enable_auto_update": False,
    # Never rely on vibe's own default (accept-edits): ask before every edit, and no YOLO mode.
    "default_approval_policy": "ask",
    "enable_auto_approve": False,
    "bypass_tool_permissions": False,
}


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    tmp.chmod(0o600)
    tmp.replace(path)


def clean_claude() -> None:
    settings = load_json(CLAUDE_DIR / "settings.json")
    settings.pop("mcpServers", None)
    settings["env"] = {**(settings.get("env") or {}), **CLAUDE_ENV}
    write(CLAUDE_DIR / "settings.json", json.dumps(settings, indent=2) + "\n")
    # The state file also lists MCP servers, globally and per project.
    state_path = CLAUDE_DIR / ".claude.json"
    if state_path.exists():
        state = load_json(state_path)
        state.pop("mcpServers", None)
        for project in (state.get("projects") or {}).values():
            if isinstance(project, dict):
                project.pop("mcpServers", None)
        write(state_path, json.dumps(state, indent=2) + "\n")


def clean_vibe() -> None:
    """Keep vibe's own settings (providers, models, ...); drop MCP servers and connectors."""
    try:
        config = tomllib.loads(VIBE_CONFIG.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        config = {}
    config.pop("connectors", None)
    config.update(VIBE_FORCED)
    config["mcp_servers"] = []
    write(VIBE_CONFIG, tomli_w.dumps(config))


if __name__ == "__main__":
    clean_claude()
    clean_vibe()
