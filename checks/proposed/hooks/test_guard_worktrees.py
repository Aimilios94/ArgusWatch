"""Guard hook: the fence also covers build worktrees under C:\\Worktrees (4 Dec).

In a worktree, the file tools may not write to checks/locked/, .claude/ or .vibe/; the shell may
only read those fence folders; a test is locked from a worktree only by the exact
`git -C <root>/<name> mv [-f] checks/proposed/<f> checks/locked/<f>`, run after the user's OK.
The hook runs as Claude Code runs it: a subprocess fed the tool call as JSON. ARGUS_WORKTREES
points it at a throwaway worktree root, so nothing real is touched; works in a git-archive copy.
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
LOCKED_T = "checks/locked/nightly/test_x.py"
PROPOSED_T = "checks/proposed/nightly/test_x.py"


@pytest.fixture
def wt(tmp_path):
    """A fake worktree root with one worktree, 'ArgusWatch-demo', that has a locked test."""
    root = tmp_path / "Worktrees"
    demo = root / "ArgusWatch-demo"
    (demo / "checks" / "locked" / "nightly").mkdir(parents=True)
    (demo / LOCKED_T).write_text("def test_x(): pass\n", encoding="utf-8")
    (demo / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")  # a worktree's .git is a file
    return root


def allowed(wt: Path, tool: str, **tool_input) -> bool:
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(ROOT), ARGUS_WORKTREES=str(wt))
    payload = json.dumps({"tool_name": tool, "tool_input": tool_input}).encode()
    done = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, env=env, check=False)
    assert done.returncode in (0, 2), done.stderr.decode(errors="replace")  # 2 = blocked; anything else = crash
    return done.returncode == 0


def posix(p: Path) -> str:
    return p.as_posix()


# --- file tools: the fence folders of a worktree are read-only ------------------------


@pytest.mark.parametrize(
    "rel",
    ["checks/locked/nightly/test_x.py", "checks/locked/new.py", ".claude/hooks/guard_paths.py",
     ".claude/settings.json", ".claude/commands/end-session.md", ".vibe/config.toml"],
)
@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_file_tools_cannot_write_worktree_fence_folders(wt, tool, rel):
    assert not allowed(wt, tool, file_path=str(wt / "ArgusWatch-demo" / rel))


@pytest.mark.parametrize("rel", ["checks/proposed/nightly/test_x.py", "scripts/nightly_review.py", "docs/STATUS.md"])
def test_file_tools_may_write_the_rest_of_a_worktree(wt, rel):
    assert allowed(wt, "Write", file_path=str(wt / "ArgusWatch-demo" / rel))


def test_file_tools_may_read_worktree_fence_folders(wt):
    assert allowed(wt, "Read", file_path=str(wt / "ArgusWatch-demo" / LOCKED_T))


def test_the_main_checkout_stays_fenced(wt):
    assert not allowed(wt, "Write", file_path=str(ROOT / LOCKED_T))


# --- shell: fence folders of a worktree only read ------------------------------------


def test_shell_may_read_worktree_fence_folders(wt):
    assert allowed(wt, "Bash", command=f"cat {posix(wt)}/ArgusWatch-demo/.claude/settings.json")


@pytest.mark.parametrize("folder", [".claude/hooks/guard_paths.py", ".vibe/config.toml"])
def test_shell_cannot_change_worktree_fence_folders(wt, folder):
    target = f"{posix(wt)}/ArgusWatch-demo/{folder}"
    assert not allowed(wt, "Bash", command=f"cp a.py {target}")
    assert not allowed(wt, "PowerShell", command=f'Set-Content -Path "{target}" -Value x')


# --- locking a test from a worktree --------------------------------------------------


def test_plain_git_mv_into_a_worktrees_locked_folder_is_allowed(wt):
    cmd = f"git -C {posix(wt)}/ArgusWatch-demo mv checks/proposed/nightly/test_new.py checks/locked/nightly/test_new.py"
    assert allowed(wt, "Bash", command=cmd)


def test_git_mv_f_over_an_existing_locked_test_in_a_worktree_is_allowed(wt):
    assert allowed(wt, "Bash", command=f"git -C {posix(wt)}/ArgusWatch-demo mv -f {PROPOSED_T} {LOCKED_T}")


@pytest.mark.parametrize(
    "cmd",
    [
        "git -C {root}/ArgusWatch-demo mv -f checks/proposed/nightly/test_new.py checks/locked/nightly/test_new.py",
        "git -C {root}/ArgusWatch-demo mv -f checks/proposed/nightly/test_x.py checks/locked/nightly/other.py",
        "git -C {root}/ArgusWatch-gone mv " + PROPOSED_T + " " + LOCKED_T,  # no such worktree
        "git -C {root}/.. mv " + PROPOSED_T + " " + LOCKED_T,
        "git -C {root}/ArgusWatch-demo/sub mv " + PROPOSED_T + " " + LOCKED_T,
        "git -C C:/Elsewhere/ArgusWatch-demo mv " + PROPOSED_T + " " + LOCKED_T,
        "git -C {root}/ArgusWatch-demo mv " + LOCKED_T + " " + PROPOSED_T,  # out of locked
        "git -C {root}/ArgusWatch-demo mv --force " + PROPOSED_T + " " + LOCKED_T,
        "git -C {root}/ArgusWatch-demo mv " + PROPOSED_T + " " + LOCKED_T + " && rm -rf checks",
        "cd {root}/ArgusWatch-demo && git mv " + PROPOSED_T + " " + LOCKED_T,
        "git -C {root}/ArgusWatch-demo rm " + LOCKED_T,
    ],
)
def test_every_other_move_or_change_in_a_worktrees_locked_folder_is_blocked(wt, cmd):
    assert not allowed(wt, "Bash", command=cmd.format(root=posix(wt)))


# --- deny rules mirror the hook --------------------------------------------------------


def test_settings_deny_the_worktree_fence_folders():
    deny = json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]["deny"]
    for tool in ("Edit", "Write"):
        for folder in ("checks/locked", ".claude", ".vibe"):
            assert f"{tool}(//c/Worktrees/*/{folder}/**)" in deny
