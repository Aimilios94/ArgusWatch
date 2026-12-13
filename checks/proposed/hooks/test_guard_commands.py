"""Guard hook behavior and the owner-only Claude Code file fence.

Claude Code's deny rules cover all of .claude/ in the main checkout and in worktrees under C:/Worktrees.
The hook tests exercise the standalone hook, including its command exception for file tools and its
read-only shell behavior. The hook runs against a throwaway project and worktree root
(CLAUDE_PROJECT_DIR, ARGUS_WORKTREES), so nothing real is touched; works in a git-archive copy.
The checks/locked/ deny rules cover files while preserving the hook's allowed first-level mkdir.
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


@pytest.mark.parametrize("place", ["main", "worktree"])
@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_file_tools_may_not_write_in_commands_backup(env, place, tool):
    backup = where(env, place) / ".claude" / "commands_backup"
    backup.mkdir()
    assert not allowed(env, tool, file_path=str(backup / "test.md"))


# --- shell: unchanged, read-only for all of .claude/ ------------------------------------


def test_shell_still_may_only_read_commands(env):
    assert allowed(env, "Bash", command="cat .claude/commands/end-session.md")
    assert not allowed(env, "Bash", command="cp x.md .claude/commands/end-session.md")
    assert not allowed(env, "PowerShell", command='Set-Content -Path ".claude/commands/x.md" -Value x')


@pytest.mark.parametrize("rel", [".claude/commands/new.md", ".vibe/config.toml"])
@pytest.mark.parametrize(
    "tool, command", [("Bash", 'cp x.md "{path}"'), ("PowerShell", 'Set-Content -Path "{path}" -Value x')]
)
def test_shell_may_not_write_worktree_fence_files(env, tool, command, rel):
    target = where(env, "worktree") / rel
    assert not allowed(env, tool, command=command.format(path=target.as_posix()))


@pytest.mark.parametrize("place", ["main", "worktree"])
@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_shell_may_make_one_new_first_level_locked_subfolder(env, place, tool):
    root = where(env, place)
    locked = root / "checks" / "locked"
    locked.mkdir(parents=True)
    target = locked / "new_sub-1"
    if place == "main":
        target = target.relative_to(root)
    assert allowed(env, tool, command=f"mkdir {target.as_posix()}")
    assert not allowed(env, tool, command=f"mkdir {target.as_posix()}/nested")


@pytest.mark.parametrize("place", ["main", "worktree"])
@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_file_tools_may_not_write_at_the_first_level_locked_mkdir_target(env, place, tool):
    locked = where(env, place) / "checks" / "locked"
    locked.mkdir(parents=True)
    assert not allowed(env, tool, file_path=str(locked / "new_sub-1"))


# --- deny rules -------------------------------------------------------------------------


def test_deny_rules_fence_all_claude_files_and_keep_locked_mkdir():
    deny = set(json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]["deny"])
    for tool in ("Edit", "Write"):
        for rule in (
            "/checks/locked/*/*",  # anything inside a subfolder: files, nested folders, names with no dot
            "/checks/locked/**/*.*",  # every file with an extension, at any depth
            "/.claude/**",
            "/.claude/settings.json",
            "/.claude/hooks/**",
            "/.vibe/**",
            "//c/Worktrees/*/checks/locked/*/*",
            "//c/Worktrees/*/checks/locked/**/*.*",
            "//c/Worktrees/*/.claude/**",
            "//c/Worktrees/*/.claude/settings.json",
            "//c/Worktrees/*/.claude/settings.local.json",
            "//c/Worktrees/*/.claude/hooks/**",
            "//c/Worktrees/*/.claude/helpers/**",
            "//c/Worktrees/*/.vibe/**",
        ):
            assert f"{tool}({rule})" in deny
        for broad in (
            "/checks/locked/**",  # would refuse the hook's one allowed `mkdir checks/locked/<name>`
            "//c/Worktrees/*/checks/locked/**",
        ):
            assert f"{tool}({broad})" not in deny
