"""Guard hook: Claude Code may edit .claude/commands/ with the file tools (4 Dec); the rest stays fenced.

In the main checkout and in a worktree under C:/Worktrees, Write/Edit may change .claude/commands/**.
Every other path in .claude/ (settings.json, settings.local.json, hooks/, helpers/), .vibe/ and
checks/locked/ stays blocked; the shell still may only read, diff or git add .claude/ (commands too).
The deny rules for checks/locked/ cover every file in it but not a new first-level subfolder itself
(5 Dec): Claude Code checks `mkdir`'s path against Edit deny rules, so `checks/locked/**` refused the one
`mkdir checks/locked/<name>` the hook allows, and an allow rule can't override a deny.
The hook runs as Claude Code runs it, against a throwaway project and worktree root
(CLAUDE_PROJECT_DIR, ARGUS_WORKTREES), so nothing real is touched; works in a git-archive copy.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / ".claude" / "hooks" / "guard_paths.py"
SETTINGS = ROOT / ".claude" / "settings.json"
FENCED = [
    ".claude/settings.json",
    ".claude/settings.local.json",
    ".claude/hooks/guard_paths.py",
    ".claude/hooks/new_hook.py",
    ".claude/helpers/github_mcp_headers.py",
    ".claude/commands",  # the folder name itself, not a file inside it
    ".claude/commands/../settings.json",
    ".claude/new.md",
    ".vibe/config.toml",
    "checks/locked/nightly/test_x.py",
]
EDITABLE = [".claude/commands/end-session.md", ".claude/commands/new-command.md"]


@pytest.fixture
def env(tmp_path):
    proj = tmp_path / "Project"
    (proj / ".claude" / "commands").mkdir(parents=True)
    (proj / ".claude" / "commands" / "end-session.md").write_text("# end\n", encoding="utf-8")
    worktrees = tmp_path / "Worktrees"
    demo = worktrees / "ArgusWatch-demo"
    (demo / ".claude" / "commands").mkdir(parents=True)
    (demo / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    return proj, worktrees


def allowed(env, tool: str, **tool_input) -> bool:
    proj, worktrees = env
    run_env = dict(os.environ, CLAUDE_PROJECT_DIR=str(proj), ARGUS_WORKTREES=str(worktrees))
    payload = json.dumps({"tool_name": tool, "tool_input": tool_input}).encode()
    done = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, env=run_env, check=False)
    assert done.returncode in (0, 2), done.stderr.decode(errors="replace")  # 2 = blocked; anything else = crash
    return done.returncode == 0


def where(env, place: str) -> Path:
    return env[0] if place == "main" else env[1] / "ArgusWatch-demo"


# --- file tools -------------------------------------------------------------------------


@pytest.mark.parametrize("place", ["main", "worktree"])
@pytest.mark.parametrize("tool", ["Write", "Edit"])
@pytest.mark.parametrize("rel", EDITABLE)
def test_file_tools_may_edit_commands(env, place, tool, rel):
    assert allowed(env, tool, file_path=str(where(env, place) / rel))


@pytest.mark.parametrize("place", ["main", "worktree"])
@pytest.mark.parametrize("tool", ["Write", "Edit"])
@pytest.mark.parametrize("rel", FENCED)
def test_file_tools_may_not_write_the_rest_of_the_fence(env, place, tool, rel):
    assert not allowed(env, tool, file_path=str(where(env, place) / rel))


@pytest.mark.parametrize("place", ["main", "worktree"])
def test_an_extended_path_cannot_reach_the_hooks_through_commands(env, place):
    target = where(env, place) / ".claude" / "commands" / ".." / "hooks" / "guard_paths.py"
    assert not allowed(env, "Write", file_path="\\\\?\\" + str(target))


def test_a_relative_path_into_commands_is_allowed_and_into_hooks_is_not(env):
    assert allowed(env, "Edit", file_path=".claude/commands/end-session.md")
    assert not allowed(env, "Edit", file_path=".claude/hooks/guard_paths.py")


# --- shell: unchanged, read-only for all of .claude/ ------------------------------------


def test_shell_still_may_only_read_commands(env):
    assert allowed(env, "Bash", command="cat .claude/commands/end-session.md")
    assert not allowed(env, "Bash", command="cp x.md .claude/commands/end-session.md")
    assert not allowed(env, "PowerShell", command='Set-Content -Path ".claude/commands/x.md" -Value x')


# --- deny rules -------------------------------------------------------------------------


def test_deny_rules_keep_hooks_settings_and_locked_and_leave_commands_open():
    deny = set(json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]["deny"])
    for tool in ("Edit", "Write"):
        for rule in (
            "/checks/locked/*/*",  # anything inside a subfolder: files, nested folders, names with no dot
            "/checks/locked/**/*.*",  # every file with an extension, at any depth
            "/.claude/settings.json",
            "/.claude/hooks/**",
            "/.vibe/**",
            "//c/Worktrees/*/checks/locked/*/*",
            "//c/Worktrees/*/checks/locked/**/*.*",
            "//c/Worktrees/*/.claude/settings.json",
            "//c/Worktrees/*/.claude/settings.local.json",
            "//c/Worktrees/*/.claude/hooks/**",
            "//c/Worktrees/*/.claude/helpers/**",
            "//c/Worktrees/*/.vibe/**",
        ):
            assert f"{tool}({rule})" in deny
        for broad in (
            "/.claude/**",
            "/.claude/commands/**",
            "//c/Worktrees/*/.claude/**",
            "//c/Worktrees/*/.claude/commands/**",
            "/checks/locked/**",  # would refuse the hook's one allowed `mkdir checks/locked/<name>`
            "//c/Worktrees/*/checks/locked/**",
        ):
            assert f"{tool}({broad})" not in deny
