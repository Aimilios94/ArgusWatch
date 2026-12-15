"""Hourly sync of the read-only Obsidian copy of ArgusWatch. Plain script, no AI. Local only, never committed.

1. Fetch github and check out refs/remotes/github/master detached in the vault.
2. Writes _live/usage.md from the builder's runs/usage/latest.json (missing = unknown).
3. Notes which bookmarked files appear in Obsidian's recently-opened list (_me/opened.json), for the 2-week review.
With --setup it also writes the bookmarks, only if there are none yet.
"""

import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

VAULT = Path("C:/Vault/ArgusWatch")
USAGE = Path("C:/Projects/ArgusWatch/runs/usage/latest.json")
BOOKMARKS = [
    "docs/STATUS.md",
    "_live/usage.md",
    "docs/learning/routing.md",
    "docs/USAGE.md",
    "docs/learning/process.md",
    "docs/learning/findings.md",
]
MODELS = {"claude": "Claude", "codex": "Codex"}
WINDOWS = {"five_hour": "5-hour", "seven_day": "weekly"}
RANK = {"green": 0, "amber": 1, "red": 2}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(path)


def pull():
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")
    commands = (
        ["fetch", "github"],
        ["checkout", "--detach", "refs/remotes/github/master"],
    )
    try:
        for arguments in commands:
            subprocess.run(
                ["git", "-C", str(VAULT), *arguments],
                capture_output=True,
                timeout=120,
                env=env,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
            )
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def window(entry, now):
    """(percent or None, reset text, colour). A passed reset makes the reading unknown."""
    entry = entry if isinstance(entry, dict) else {}
    used, resets = entry.get("used_percentage"), entry.get("resets_at")
    try:
        expired = datetime.fromisoformat(resets) <= now
    except (TypeError, ValueError):
        expired, resets = False, "unknown"
    if expired or isinstance(used, bool) or not isinstance(used, (int, float)) or not 0 <= used < float("inf"):
        return None, "unknown" if expired else resets, "amber"
    return used, resets, "green" if used < 70 else "amber" if used < 85 else "red"


def usage_page(data, pulled, now):
    data = data if isinstance(data, dict) else {}
    rows, tight, low = [], [], []
    for key, name in MODELS.items():
        section = data.get(key) if isinstance(data.get(key), dict) else {}
        worst = "green"
        for field, label in WINDOWS.items():
            used, resets, colour = window(section.get(field), now)
            worst = max(worst, colour, key=RANK.get)
            shown = "unknown" if used is None else f"{used:.0f}%"
            rows.append(f"| {name} | {label} | {shown} | {resets} | {colour} | {section.get('read_at', 'unknown')} |")
        if worst == "amber":
            tight.append(name)
        elif worst == "red":
            low.append(name)
    labels = ([f"tight: {', '.join(tight)}"] if tight else []) + ([f"low: {', '.join(low)}"] if low else [])
    return "\n".join(
        [
            "# Usage now",
            "",
            f"**Mode:** {'; '.join(labels) or 'normal'}",
            "",
            "| Model | Window | Used | Resets (UTC) | Colour | Read (UTC) |",
            "|---|---|---|---|---|---|",
            *rows,
            "",
            "Mistral and paid credits are not in this file (screenshots only) and not part of the mode.",
            f"Page written {now:%Y-%m-%d %H:%M} UTC; vault update {'ok' if pulled else 'FAILED'}.",
            "",
        ]
    )


def note_opened(now):
    workspace = read_json(VAULT / ".obsidian" / "workspace.json")
    recent = workspace.get("lastOpenFiles") if isinstance(workspace, dict) else None
    path = VAULT / "_me" / "opened.json"
    seen = read_json(path)
    seen = seen if isinstance(seen, dict) else {"since": f"{now:%Y-%m-%d}", "last_seen": {}}
    for item in recent if isinstance(recent, list) else []:
        if item in BOOKMARKS:
            seen["last_seen"][item] = f"{now:%Y-%m-%d}"
    write(path, json.dumps(seen, indent=2) + "\n")


def bookmarks():
    path = VAULT / ".obsidian" / "bookmarks.json"
    if not path.exists():
        now = int(time.time() * 1000)
        items = [{"type": "file", "ctime": now, "path": name} for name in BOOKMARKS]
        write(path, json.dumps({"items": items}, indent=2) + "\n")


def main():
    now = datetime.now(UTC)
    pulled = pull()
    write(VAULT / "_live" / "usage.md", usage_page(read_json(USAGE), pulled, now))
    note_opened(now)
    if "--setup" in sys.argv:
        bookmarks()
    return 0 if pulled else 1


if __name__ == "__main__":
    sys.exit(main())
