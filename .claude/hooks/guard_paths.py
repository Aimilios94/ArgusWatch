"""PreToolUse guard for Claude Code in ArgusWatch.

Blocks the tool call (exit 2) when it:
- writes to checks/locked/ (file tools, or a shell command naming that path);
- reads or writes the repo's .env (file tools or shell);
- runs `docker compose config` without --no-interpolate (that prints secrets);
- runs Vibe without --worktree, or with --auto-approve / --yolo (they skip Vibe's denylist).
  Vibe is found by name, full or quoted path, or inside wrappers (cmd /c, powershell -c,
  bash -c, env, Start-Process, ...); each Vibe call in a command is checked on its own.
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
# A Vibe program token anywhere: vibe, vibe.exe, mistral-vibe, with or without a path or quotes.
VIBE_TOKEN_RE = re.compile(
    r"""(?:^|(?<=[\s"'(=&`]))(?:[^\s"';&|`]*[\\/])?(?:mistral-)?vibe(?:\.exe)?(?=$|[\s"')`])""",
    re.IGNORECASE,
)
VIBE_INFO_RE = re.compile(r"""^["']?\s+(?:-v|--version|-h|--help|help|config|mcp)(?=$|[\s"'])""", re.IGNORECASE)
VIBE_BYPASS_RE = re.compile(r"(?<![\w-])(--auto-approve|--yolo)(?![\w-])")
VIBE_WORKTREE_RE = re.compile(r"(?<![\w-])--worktree(?![\w-])")
SEGMENT_SPLIT_RE = re.compile(r";|&&|\|\||\||\n")
# Commands that only mention Vibe as text (searching, printing, git messages), never run it.
MENTION_ONLY_RE = re.compile(
    r"""^\s*\(?\s*(?:\w+=\S*\s+)*(?:grep|rg|cat|head|tail|ls|echo|printf|git|wc|which|where"""
    r"""|Select-String|Get-Content|Get-ChildItem|Get-Command|Write-Output|Write-Host)(?=\s|$)""",
    re.IGNORECASE,
)
SUBCOMMAND_RE = re.compile(r"\$\(|`|\(")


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
    for segment in SEGMENT_SPLIT_RE.split(cmd):
        # Mention-only, unless something inside could still run a command: $( ), backticks, ( ).
        if MENTION_ONLY_RE.match(segment) and not SUBCOMMAND_RE.search(segment.lstrip(" (")):
            continue
        tokens = list(VIBE_TOKEN_RE.finditer(segment))
        for i, token in enumerate(tokens):
            end = tokens[i + 1].start() if i + 1 < len(tokens) else len(segment)
            rest = segment[token.end():end]
            if VIBE_INFO_RE.match(rest):
                continue
            if VIBE_BYPASS_RE.search(rest):
                block("Vibe may not run with --auto-approve or --yolo (they skip its denylist)")
            if not VIBE_WORKTREE_RE.search(rest):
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
    except Exception as exc:  # noqa: BLE001 - fail closed on any error
        block(f"guard crashed ({exc!r}); blocked to be safe")
    sys.exit(0)


main()
