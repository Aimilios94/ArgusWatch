"""PreToolUse guard for Claude Code in ArgusWatch.

Blocks the tool call (exit 2) when it:
- writes to checks/locked/ (file tools, or a shell command naming that path);
- reads or writes the repo's .env (file tools or shell);
- runs `docker compose config` without --no-interpolate (that prints secrets);
- runs Vibe without --worktree, or with --auto-approve / --yolo (they skip Vibe's denylist).
  Vibe is found by name (vibe, vibe-*, mistral-vibe), full or quoted path, or inside wrappers
  (cmd /c, powershell -c, bash -c, env, Start-Process, ...); each Vibe call is checked on its own;
- runs Codex with --dangerously-bypass-approvals-and-sandbox, --yolo or the danger-full-access
  sandbox mode, in any spelling (`-s`, `--sandbox=`, `-c sandbox_mode=…`), found like Vibe;
  Text that only mentions Vibe or Codex is not a call: a search, print or git command (its quoted
  text included, unless it holds `$(` or a backtick), and a quoted heredoc fed to one of them,
  unless the command pipes into a shell or interpreter (`| sh`, `| bash`, `| iex`, ...).
  Command separators and `<<` inside quotes, or escaped with a backslash, are plain text;
- defines or uses a git alias that could run a program (`git -c alias.…`, `-c key=!…`,
  `git config … alias.… !…`);
- changes the fence files (.claude/, .vibe/) from the shell: only reading, diffing and
  `git add` may name them there;
- writes, from the file tools, to .claude/ or .vibe/, in the project or in a worktree under
  C:/Worktrees, and to checks/locked/ inside a worktree. Since 4 Dec the file tools may edit
  .claude/commands/** (slash commands); settings, hooks and helpers stay fenced. The deny
  rules in settings.json cover the same paths.
Read-only git may name a folder with `git -C <path>`; `--output` (writes a file) is never read-only.
Shell commands naming checks/locked are allowed only if read-only, or one of these exact
moves with no `.` or `..` segments, each run only after the user's OK in the session:
- `git mv checks/proposed/<f> checks/locked/<f>` (locking a new check);
- `git mv -f checks/proposed/<f> checks/locked/<f>`, the same file path on both sides, and
  only over a locked check that exists (replacing it with its approved new version).
  The hook cannot see the content: the user's OK must name the file, after the user has
  seen the diff between the locked and the proposed version.
- the same two moves inside a worktree, as `git -C C:/Worktrees/<name> mv ...` (the shell
  cannot stay in a worktree between calls), only for an existing worktree under C:/Worktrees
  whose name has only ASCII letters, digits, `_` and `-`.
Every move takes one existing file from checks/proposed/; no folder is moved into checks/locked/.
A new subfolder is made, just before the approved move, only by the exact
`mkdir checks/locked/<name>` (in a worktree: `mkdir C:/Worktrees/<wt>/checks/locked/<name>`):
one level, a plain ASCII name, and only if it does not exist yet.
Fails closed: if this script crashes, the call is blocked.
Not covered: commands that change locked files without naming them (git checkout,
reset, globs). The reviewer's `git status -- checks/locked` check catches those.
Nor file paths that reach the same folder another way (a UNC admin share, a subst drive);
the //?/ and //./ prefixes are dropped before the check.
"""
import json
import os
import re
import sys
from pathlib import Path

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2]).resolve()
LOCKED = os.path.normcase(str((PROJECT / "checks" / "locked").resolve()))
# Build worktrees live here (AGENTS.md rule 13). ARGUS_WORKTREES is for the hook's own tests.
WORKTREES = Path(os.environ.get("ARGUS_WORKTREES") or r"C:\Worktrees").resolve()

WRITE_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob"}
SHELL_TOOLS = {"Bash", "PowerShell"}

ENV_RE = re.compile(r"(?<![\w.-])\.env(?![\w.-])")  # .env, not .env.example or x.env
LOCKED_RE = re.compile(r"checks[\\/]+locked", re.IGNORECASE)
COMPOSE_CONFIG_RE = re.compile(r"\bcompose\b[^;&|]*\bconfig\b")
# Locking a new check: one ASCII path on each side; the source must be one existing file (approved_move).
GIT_MV_RE = re.compile(r"git mv checks/proposed/([0-9A-Za-z_./-]+) checks/locked/[0-9A-Za-z_./-]+")
# Replacing a locked check: -f only, one ASCII file path (with an extension), the same on both sides.
GIT_MV_FORCE_RE = re.compile(r"git mv -f checks/proposed/([0-9A-Za-z_./-]+\.[0-9A-Za-z]+) checks/locked/\1")
# The worktree root as a shell command may write it: C:/Worktrees, C:\Worktrees or /c/Worktrees.
_drive, _rest = WORKTREES.as_posix().split(":", 1) if ":" in WORKTREES.as_posix() else ("", WORKTREES.as_posix())
_SEP = r"[\\/]+"
_ROOT = _SEP.join(re.escape(p) for p in _rest.strip("/").split("/"))
WT_ROOT_RE = rf"(?:{re.escape(_drive)}:|/{re.escape(_drive.lower())})?{_SEP}{_ROOT}" if _drive else _SEP + _ROOT
# The fence folders of a worktree in a shell command: <root>/<name>/.claude or /.vibe.
WT_FENCE_RE = re.compile(
    rf"""{WT_ROOT_RE}{_SEP}[^\\/\r\n]+?{_SEP}\.(?:claude|vibe)(?=[\\/\s"']|$)""", re.IGNORECASE
)
# Moves into a worktree's checks/locked/: `git -C C:/Worktrees/<name> mv [-f] checks/proposed/<f> checks/locked/<f>`.
GIT_MV_WT_RE = re.compile(
    r"git -C (?i:" + re.escape(WORKTREES.as_posix()) + r")/([0-9A-Za-z_-]+) mv (-f )?"
    r"checks/proposed/([0-9A-Za-z_./-]+) checks/locked/([0-9A-Za-z_./-]+)"
)
# One new subfolder of checks/locked/: `mkdir checks/locked/<name>`, or the same inside a worktree.
MKDIR_RE = re.compile(r"mkdir checks/locked/([0-9A-Za-z][0-9A-Za-z_-]*)")
MKDIR_WT_RE = re.compile(
    r"mkdir (?i:" + re.escape(WORKTREES.as_posix()) + r")/([0-9A-Za-z_-]+)"
    r"/checks/locked/([0-9A-Za-z][0-9A-Za-z_-]*)"
)
ASCII_FILE_RE = re.compile(r"[0-9A-Za-z_./-]+\.[0-9A-Za-z]+")
READ_ONLY = re.compile(
    r"(ls|cat|head|tail|wc|grep|rg|git (?:-C \S+ )?(diff|log|status|show|ls-files)"
    r"|uv run pytest|uv run ruff check|Get-ChildItem|Get-Content)\b"
)
UNSAFE = re.compile(r"[>;&|`]|\$\(|--fix|--output|-delete|-exec|\bsed\b|\btee\b")
# //?/C:/... and //./C:/... (either slash) name the same file as C:/...
DEVICE_PREFIX_RE = re.compile(r"^[\\/]{2}[?.][\\/]")
DOT_SEGMENT_RE = re.compile(r"(?:^|[\s/])\.\.?(?=/|\s|$)")
# The project's fence folders in a shell command: .claude/ or .vibe/ (relative, ./, or under ArgusWatch).
# Not ~/.claude or ~/.vibe elsewhere (Vibe's worktrees, Claude's memory), which are preceded by a /.
FENCE_RE = re.compile(
    r"""(?:(?:^|(?<=[\s"'=]))(?:\./|\.\\)?|ArgusWatch[\\/]+)\.(?:claude|vibe)(?=[\\/\s"']|$)""",
    re.IGNORECASE,
)
FENCE_READ_ONLY = re.compile(
    r"(ls|cat|head|tail|wc|grep|rg|cmp|diff|file|git (?:-C \S+ )?(diff|log|status|show|ls-files|add)"
    r"|Get-ChildItem|Get-Content)\b"
)
# A Vibe program token anywhere: vibe, vibe-acp, vibe-app-server, mistral-vibe (.exe or not),
# with or without a path or quotes.
VIBE_TOKEN_RE = re.compile(
    r"""(?:^|(?<=[\s"'(=&`]))(?:[^\s"';&|`]*[\\/])?(?:mistral-)?vibe(?:-[\w-]+)?(?:\.exe)?(?=$|[\s"')`])""",
    re.IGNORECASE,
)
# Inert calls only; `vibe mcp` can change Vibe's global settings, so it is not exempt.
VIBE_INFO_RE = re.compile(r"""^["']?\s+(?:-v|--version|-h|--help|help|config)(?=$|[\s"'])""", re.IGNORECASE)
VIBE_BYPASS_RE = re.compile(r"(?<![\w-])(--auto-approve|--yolo)(?![\w-])")
VIBE_WORKTREE_RE = re.compile(r"(?<![\w-])--worktree(?![\w-])")
# A Codex program token: codex (.exe/.cmd/.js or not), with or without a path or quotes.
CODEX_TOKEN_RE = re.compile(
    r"""(?:^|(?<=[\s"'(=&`]))(?:[^\s"';&|`]*[\\/])?codex(?:\.exe|\.cmd|\.js)?(?=$|[\s"')`])""",
    re.IGNORECASE,
)
CODEX_BYPASS_RE = re.compile(
    r"(?<![\w-])(?:--dangerously-bypass-approvals-and-sandbox|--yolo)(?![\w-])|danger-full-access",
    re.IGNORECASE,
)
# A heredoc start: <<WORD, <<-WORD, <<'WORD' or <<"WORD" (a quoted word: the body is not expanded).
HEREDOC_RE = re.compile(r"""<<-?\s*(['"]?)([\w.-]+)\1""")
# git aliases that can run any program: -c alias.x=..., -c key=!..., git config ... alias.x ... !
GIT_ALIAS_RE = re.compile(
    r"""\bgit\b[^;&|\n]*?(?:\s-c\s*["']?alias\.|\s-c\s*["']?[\w.-]+=["']?!|\sconfig\b[^;&|\n]*\balias\.[^;&|\n]*!)""",
    re.IGNORECASE,
)
# Commands that only mention Vibe as text (searching, printing, git messages), never run it.
MENTION_ONLY_RE = re.compile(
    r"""^\s*\(?\s*(?:\w+=\S*\s+)*(?:grep|rg|cat|head|tail|ls|echo|printf|git|wc|which|where"""
    r"""|Select-String|Get-Content|Get-ChildItem|Get-Command|Write-Output|Write-Host)(?=\s|$)""",
    re.IGNORECASE,
)
SUBCOMMAND_RE = re.compile(r"\$\(|`|\(")
# A pipe into a shell or interpreter that runs what it reads: `... | sh`, `| bash -s`, `| iex`.
SHELL_PIPE_RE = re.compile(
    r"""\|\s*(?:\S*[\\/])?(?:sh|bash|zsh|dash|ksh|fish|cmd|powershell|pwsh|python3?|node|iex|Invoke-Expression)"""
    r"""(?:\.exe)?(?=$|[\s;&|)"'])""",
    re.IGNORECASE,
)
SEPARATORS = ("&&", "||", ";", "|", "&", "\n")  # including a lone & (runs the next command in bash and cmd)


def split_segments(cmd: str) -> list[str]:
    """The command's parts, split at separators outside quotes. A heredoc body is skipped when it
    can't run anything: fed to a mention-only command, and quoted or free of `$(` and backticks.
    Any other body is split into lines and checked like commands."""
    segments, buf, quote, i = [], [], "", 0
    pending: list[tuple[str, bool, str]] = []  # (end word, quoted, the segment that opened it)
    openers: list[tuple[str, bool]] = []  # heredocs opened in the current segment, outside quotes
    while i < len(cmd):
        ch = cmd[i]
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
            elif ch == "\\" and quote == '"' and i + 1 < len(cmd):
                buf.append(cmd[i + 1])
                i += 1
            i += 1
            continue
        if ch == "\\" and i + 1 < len(cmd):  # an escaped character outside quotes is plain text
            buf.append(cmd[i : i + 2])
            i += 2
            continue
        if ch in "'\"":
            quote = ch
            buf.append(ch)
            i += 1
            continue
        if cmd.startswith("<<<", i):  # a here-string, not a heredoc
            buf.append("<<<")
            i += 3
            continue
        heredoc = HEREDOC_RE.match(cmd, i) if cmd.startswith("<<", i) else None
        if heredoc:  # only outside quotes: a quoted "<<EOF" is plain text
            openers.append((heredoc.group(2), bool(heredoc.group(1))))
            buf.append(heredoc.group(0))
            i = heredoc.end()
            continue
        sep = next((s for s in SEPARATORS if cmd.startswith(s, i)), "")
        if not sep:
            buf.append(ch)
            i += 1
            continue
        segment = "".join(buf)
        segments.append(segment)
        buf = []
        pending.extend((word, quoted, segment) for word, quoted in openers)
        openers = []
        if sep != "\n":
            i += len(sep)
            continue
        i += 1
        while pending:  # heredoc bodies start on the next line
            word, quoted, opener = pending.pop(0)
            end = cmd.find("\n", i)
            body_lines = []
            while True:
                line = cmd[i:] if end < 0 else cmd[i:end]
                i = len(cmd) if end < 0 else end + 1
                if line.strip() == word or end < 0 and not line:
                    break
                body_lines.append(line)
                if end < 0:
                    break
                end = cmd.find("\n", i)
            body = "\n".join(body_lines)
            inert = mention_only(opener.lstrip()) and (quoted or not re.search(r"\$\(|`", body))
            if not inert:
                segments.extend(body_lines)
    segments.append("".join(buf))
    return segments


def active_text(segment: str) -> str:
    """The parts of a segment the shell would still run: no single-quoted text, and only `$(` and
    backticks from double-quoted text."""
    out, quote, i = [], "", 0
    while i < len(segment):
        ch = segment[i]
        if quote:
            if ch == quote:
                quote = ""
            elif quote == '"' and ch == "\\":
                i += 1  # an escaped character inside double quotes never ends them
            elif quote == '"' and (ch == "`" or segment.startswith("$(", i)):
                out.append(ch if ch == "`" else "$(")
        elif ch == "\\":
            out.append(segment[i : i + 2])  # escaped outside quotes: plain text, never a quote
            i += 1
        elif ch in "'\"":
            quote = ch
        else:
            out.append(ch)
        i += 1
    return "".join(out)


def mention_only(segment: str) -> bool:
    """A search, print or git command that can't start another program."""
    return bool(MENTION_ONLY_RE.match(segment)) and not SUBCOMMAND_RE.search(active_text(segment.lstrip(" (")))


def block(reason: str) -> None:
    print(f"Blocked by .claude/hooks/guard_paths.py: {reason}", file=sys.stderr)
    sys.exit(2)


def full_path(path: str) -> str:
    """The path made absolute, resolved and case-folded, after dropping a device prefix."""
    p = Path(DEVICE_PREFIX_RE.sub("", path))
    if not p.is_absolute():
        p = PROJECT / p
    return os.path.normcase(str(p.resolve()))


def under_locked(path: str) -> bool:
    full = full_path(path)
    return full == LOCKED or full.startswith(LOCKED + os.sep)


def fence_folder(parts: tuple[str, ...]) -> str:
    """'.claude/' or '.vibe/' for a path (parts below a checkout's root) the file tools may not write."""
    if not parts or parts[0] not in (".claude", ".vibe"):
        return ""
    if parts[0] == ".claude" and len(parts) >= 3 and parts[1] == "commands":
        return ""  # slash commands: editable since 4 Dec
    return parts[0] + "/"


def in_project_fence(path: str) -> str:
    """'.claude/' or '.vibe/' if the path is a fenced part of the project's own folders; else ''."""
    try:
        parts = Path(full_path(path)).relative_to(os.path.normcase(str(PROJECT))).parts
    except ValueError:
        return ""
    return fence_folder(parts)


def in_worktree_fence(path: str) -> str:
    """'checks/locked/', '.claude/' or '.vibe/' if the path is inside that folder of a worktree; else ''."""
    try:
        parts = Path(full_path(path)).relative_to(os.path.normcase(str(WORKTREES))).parts
    except ValueError:
        return ""
    if len(parts) >= 3 and parts[1:3] == ("checks", "locked"):
        return "checks/locked/"
    return fence_folder(parts[1:])


def approved_move(cmd: str) -> bool:
    """One of the exact moves of one existing file into checks/locked/ (each needs the user's OK)."""
    plain = GIT_MV_RE.fullmatch(cmd)
    if plain:  # one file, never a folder
        return (PROJECT / "checks" / "proposed" / plain.group(1)).is_file()
    force = GIT_MV_FORCE_RE.fullmatch(cmd)
    if force:  # -f only replaces a locked check that exists; a new check uses the plain git mv.
        f = force.group(1)
        return (PROJECT / "checks" / "proposed" / f).is_file() and (PROJECT / "checks" / "locked" / f).is_file()
    wt = GIT_MV_WT_RE.fullmatch(cmd)
    if not wt:
        return False
    name, force_flag, src, dst = wt.groups()
    root = WORKTREES / name
    if not (root / ".git").exists():  # an existing git worktree only
        return False
    if not (root / "checks" / "proposed" / src).is_file():  # one file, never a folder
        return False
    if not force_flag:
        return True
    return src == dst and bool(ASCII_FILE_RE.fullmatch(src)) and (root / "checks" / "locked" / dst).is_file()


def approved_mkdir(cmd: str) -> bool:
    """`mkdir checks/locked/<name>` in the main checkout or a worktree: one new subfolder, one level."""
    main = MKDIR_RE.fullmatch(cmd)
    if main:
        locked, name = PROJECT / "checks" / "locked", main.group(1)
    else:
        wt = MKDIR_WT_RE.fullmatch(cmd)
        if not wt or not (WORKTREES / wt.group(1) / ".git").exists():
            return False
        locked, name = WORKTREES / wt.group(1) / "checks" / "locked", wt.group(2)
    return locked.is_dir() and not (locked / name).exists()


def is_env(path: str) -> bool:
    return Path(path).name.lower() == ".env"


def check_codex(segment: str) -> None:
    tokens = list(CODEX_TOKEN_RE.finditer(segment))
    if tokens and CODEX_BYPASS_RE.search(segment[tokens[0].end():]):
        block("Codex may not run with --dangerously-bypass-approvals-and-sandbox, --yolo or danger-full-access")


def check_vibe(cmd: str) -> None:
    # Text piped into a shell runs: then no part of the command counts as mention-only.
    piped_to_shell = bool(SHELL_PIPE_RE.search(cmd))
    for segment in split_segments(cmd):
        # Mention-only, unless something inside could still run a command: $( ), backticks, ( ).
        if mention_only(segment) and not piped_to_shell:
            continue
        check_codex(segment)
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
        fenced = in_worktree_fence(path)
        if fenced:
            block(f"{fenced} in a worktree is read-only for agents (except .claude/commands/)")
        fenced = in_project_fence(path)
        if fenced:
            block(f"{fenced} is read-only for agents (except .claude/commands/)")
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
        if GIT_ALIAS_RE.search(cmd):
            block("git aliases that can run programs (-c alias., -c key=!, config alias. !) are not allowed")
        fence = FENCE_RE.search(cmd) or WT_FENCE_RE.search(cmd)
        if fence and not (FENCE_READ_ONLY.match(cmd) and not UNSAFE.search(cmd)):
            block(".claude/ and .vibe/ are the fence files: the shell may only read, diff or git add them")
        if LOCKED_RE.search(cmd):
            if (approved_move(cmd) or approved_mkdir(cmd)) and not DOT_SEGMENT_RE.search(cmd):
                return
            if READ_ONLY.match(cmd) and not UNSAFE.search(cmd):
                return
            block("only read-only commands, the approved git mv, or one new subfolder by mkdir, may touch checks/locked/")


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
