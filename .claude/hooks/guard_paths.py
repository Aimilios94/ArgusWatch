"""PreToolUse guard for Claude Code in ArgusWatch.

Blocks the tool call (exit 2) when it:
- writes to checks/locked/ (file tools, or a shell command naming that path);
- reads or writes the repo's .env (file tools or shell);
- runs `docker compose config` without --no-interpolate (that prints secrets);
- runs Vibe without --worktree, or with --auto-approve / --yolo (they skip Vibe's denylist).
Shell commands naming checks/locked are allowed only if read-only, or the exact
`git mv checks/proposed/<f> checks/locked/<f>` (which still needs the user's OK).
Fails closed: if this script crashes, the call is blocked.
Not covered: commands that change locked files without naming them (git checkout,
reset, globs). The reviewer's `git status -- checks/locked` check catches those.
"""
import json
import os
import re
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2]).resolve()
LOCKED = os.path.normcase(str((PROJECT / "checks" / "locked").resolve()))

WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob"}
SHELL_TOOLS = {"Bash", "PowerShell"}

ENV_RE = re.compile(r"(?<![\w.-])\.env(?![\w.-])")  # .env, not .env.example or x.env
LOCKED_RE = re.compile(r"checks[\\/]+locked", re.IGNORECASE)
COMPOSE_CONFIG_RE = re.compile(r"\bcompose\b[^;&|]*\bconfig\b")
GIT_MV_RE = re.compile(r"git mv checks/proposed/[\w./-]+ checks/locked/[\w./-]+")
READ_ONLY = re.compile(
    r"(ls|cat|head|tail|wc|grep|rg|git (diff|log|status|show|ls-files)"
    r"|uv run pytest|uv run ruff check|Get-ChildItem|Get-Content)\b"
)
UNSAFE = re.compile(r"[>;&|`]|\$\(|--fix|-delete|-exec|\bsed\b|\btee\b")
# Vibe as a command: at the start, or after ; & | ( (with optional spaces and VAR=value prefixes).
_VIBE_CMD = r"(?:^|[;&|(])\s*(?:\w+=\S*\s+)*vibe(?:\.exe)?"
VIBE_RE = re.compile(_VIBE_CMD + r"(?=\s|$)", re.IGNORECASE)
VIBE_INFO_RE = re.compile(_VIBE_CMD + r"\s+(?:-v|--version|-h|--help|help|config|mcp)(?=\s|$)", re.IGNORECASE)
VIBE_BYPASS_RE = re.compile(r"(?<![\w-])(--auto-approve|--yolo)(?![\w-])")
VIBE_WORKTREE_RE = re.compile(r"(?<![\w-])--worktree(?![\w-])")


def block(reason: str) -> None:
    print(f"Blocked by .claude/hooks/guard_paths.py: {reason}", file=sys.stderr)
    sys.exit(2)


def under_locked(path: str) -> bool:
    p = Path(path)
    if not p.is_absolute():
        p = PROJECT / p
    full = os.path.normcase(str(p.resolve()))
    return full == LOCKED or full.startswith(LOCKED + os.sep)


def is_env(path: str) -> bool:
    return Path(path).name.lower() == ".env"


def check_vibe(cmd: str) -> None:
    if not VIBE_RE.search(cmd) or VIBE_INFO_RE.search(cmd):
        return
    if VIBE_BYPASS_RE.search(cmd):
        block("Vibe may not run with --auto-approve or --yolo (they skip its denylist)")
    if not VIBE_WORKTREE_RE.search(cmd):
        block("Vibe must run with --worktree <branch>")


def check(tool: str, args: dict) -> None:
    if tool in WRITE_TOOLS:
        path = args.get("file_path") or args.get("notebook_path") or ""
        if under_locked(path):
            block("checks/locked/ is read-only for agents")
        if is_env(path):
            block(".env is off limits")
    elif tool in READ_TOOLS:
        for key in ("file_path", "path", "pattern", "glob"):
            value = args.get(key)
            if isinstance(value, str) and (is_env(value) or ENV_RE.search(value)):
                block(".env is off limits")
    elif tool in SHELL_TOOLS:
        cmd = (args.get("command") or "").strip()
        if ENV_RE.search(cmd):
            block("shell commands may not name .env")
        if COMPOSE_CONFIG_RE.search(cmd) and "--no-interpolate" not in cmd:
            block("use `docker compose config --no-interpolate` (plain config prints secrets)")
        check_vibe(cmd)
        if LOCKED_RE.search(cmd):
            if GIT_MV_RE.fullmatch(cmd):
                return
            if READ_ONLY.match(cmd) and not UNSAFE.search(cmd):
                return
            block("only read-only commands, or the approved git mv, may touch checks/locked/")


def main() -> None:
    try:
        data = json.loads(sys.stdin.buffer.read().decode("utf-8"))
        check(data.get("tool_name", ""), data.get("tool_input") or {})
    except SystemExit:
        raise
    except Exception as exc:  # fail closed
        block(f"guard crashed ({exc!r}); blocked to be safe")
    sys.exit(0)


main()
