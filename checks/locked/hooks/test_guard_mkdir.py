"""Guard hook: one exact mkdir for a new checks/locked/ subfolder; single-file locks only (4 Dec).

A new subfolder is made by the builder with `mkdir checks/locked/<name>` (in a worktree:
`mkdir C:/Worktrees/<wt>/checks/locked/<name>`): one level, a plain ASCII name, and only if it does
not exist yet. Nothing else may create folders there, and no folder is moved into checks/locked/:
every `git mv [-f]` moves one existing file. The hook runs as Claude Code runs it, against a
throwaway project and worktree root (CLAUDE_PROJECT_DIR, ARGUS_WORKTREES); works in a git-archive copy.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / ".claude" / "hooks" / "guard_paths.py"


def make_repo(top: Path) -> Path:
    """locked: nightly/test_x.py, a NOTES file; proposed: nightly/test_x.py, test_new.py, tést.py, newfeat/test_a.py."""
    for rel in (
        "checks/locked/nightly/test_x.py",
        "checks/locked/NOTES",  # a file, so `mkdir checks/locked/NOTES` must be refused
        "checks/proposed/nightly/test_x.py",
        "checks/proposed/nightly/test_new.py",
        "checks/proposed/nightly/tést.py",  # a non-ASCII name
        "checks/proposed/newfeat/test_a.py",
    ):
        (top / rel).parent.mkdir(parents=True, exist_ok=True)
        (top / rel).write_text("def test_x(): pass\n", encoding="utf-8")
    return top


@pytest.fixture
def env(tmp_path):
    proj = make_repo(tmp_path / "Project")
    (proj / ".git").mkdir()
    worktrees = tmp_path / "Worktrees"
    demo = make_repo(worktrees / "ArgusWatch-demo")
    (demo / ".git").write_text("gitdir: elsewhere\n", encoding="utf-8")
    return proj, worktrees


def allowed(env, tool: str, command: str) -> bool:
    proj, worktrees = env
    run_env = dict(os.environ, CLAUDE_PROJECT_DIR=str(proj), ARGUS_WORKTREES=str(worktrees))
    payload = json.dumps({"tool_name": tool, "tool_input": {"command": command}}).encode()
    done = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, env=run_env, check=False)
    assert done.returncode in (0, 2), done.stderr.decode(errors="replace")  # 2 = blocked; anything else = crash
    return done.returncode == 0


def fill(env, cmd: str) -> str:
    return cmd.format(wt=env[1].as_posix() + "/ArgusWatch-demo", root=env[1].as_posix(), backslash=str(env[1]))


# --- mkdir: one new subfolder ----------------------------------------------------------


@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_one_new_subfolder_may_be_made_in_the_main_checkout(env, tool):
    assert allowed(env, tool, "mkdir checks/locked/hooks2")


def test_one_new_subfolder_may_be_made_in_a_worktree(env):
    assert allowed(env, "Bash", fill(env, "mkdir {wt}/checks/locked/new_sub-1"))


@pytest.mark.parametrize(
    "cmd",
    [
        "mkdir checks/locked/nightly",  # exists already
        "mkdir -p checks/locked/a",
        "mkdir checks/locked/a/b",  # two levels
        "mkdir checks/locked/.hidden",
        "mkdir checks/locked/a.b",
        "mkdir checks/locked/..",
        "mkdir checks/locked/-p",
        "mkdir checks/locked/",
        "mkdir checks/locked/a checks/locked/b",
        "mkdir checks/locked/a && touch checks/locked/a/x.py",
        "mkdir checks/locked/a; cp x.py checks/locked/a/",
        "mkdir checks\\locked\\a",
        "mkdir ./checks/locked/a",
        "md checks/locked/a",
        "New-Item -ItemType Directory checks/locked/a",
        "mkdir {wt}/checks/locked/nightly",  # exists already
        "mkdir {wt}/checks/locked/a/b",
        "mkdir {root}/ArgusWatch-gone/checks/locked/a",  # no such worktree
        "mkdir {backslash}\\ArgusWatch-demo\\checks\\locked\\a",  # only the C:/ spelling
        "mkdir {root}/ArgusWatch-demo/sub/checks/locked/a",
        "mkdir checks/locked/NOTES",  # a file of that name exists
        "mkdir checks/locked/tésts",  # non-ASCII
        "mkdir checks/locked/a/",
        'mkdir "checks/locked/a"',
        "mkdir {root}/ArgusWatch-demo../checks/locked/a",  # Windows drops trailing dots: the same worktree
    ],
)
def test_every_other_way_of_making_a_folder_in_locked_is_blocked(env, cmd):
    assert not allowed(env, "Bash", fill(env, cmd))


@pytest.mark.parametrize(
    "cmd",
    [
        "mkdir -p checks/locked/a",
        "mkdir checks/locked/a/b",
        "mkdir checks/locked/nightly",
        "md checks/locked/a",
        "New-Item -ItemType Directory checks/locked/a",
    ],
)
def test_other_folder_making_is_blocked_in_powershell_too(env, cmd):
    assert not allowed(env, "PowerShell", cmd)


def test_the_lock_flow_into_a_new_subfolder_is_allowed(env):
    assert allowed(env, "Bash", "mkdir checks/locked/newfeat")
    assert allowed(env, "Bash", "git mv checks/proposed/newfeat/test_a.py checks/locked/newfeat/test_a.py")


# --- git mv: single files only --------------------------------------------------------


@pytest.mark.parametrize(
    "cmd",
    [
        "git mv checks/proposed/nightly/test_new.py checks/locked/nightly/test_new.py",
        "git mv -f checks/proposed/nightly/test_x.py checks/locked/nightly/test_x.py",
        "git -C {wt} mv checks/proposed/nightly/test_new.py checks/locked/nightly/test_new.py",
        "git -C {wt} mv -f checks/proposed/nightly/test_x.py checks/locked/nightly/test_x.py",
    ],
)
def test_moving_one_existing_file_into_locked_is_allowed(env, cmd):
    assert allowed(env, "Bash", fill(env, cmd))


@pytest.mark.parametrize(
    "cmd",
    [
        "git mv checks/proposed/newfeat checks/locked/newfeat",  # a folder
        "git mv checks/proposed/nightly checks/locked/nightly2",
        "git -C {wt} mv checks/proposed/newfeat checks/locked/newfeat",
        "git mv checks/proposed/nightly/test_gone.py checks/locked/nightly/test_gone.py",  # no such file
        "git -C {wt} mv checks/proposed/nightly/test_gone.py checks/locked/nightly/test_gone.py",
        "git mv checks/proposed/nightly/tést.py checks/locked/nightly/tést.py",  # non-ASCII
        "git mv checks/proposed/nightly/test_new.py checks/proposed/newfeat/test_a.py checks/locked/nightly/",
        "git -C {root}/ArgusWatch-demo.. mv checks/proposed/nightly/test_new.py checks/locked/nightly/test_new.py",
    ],
)
def test_moving_a_folder_or_a_missing_file_into_locked_is_blocked(env, cmd):
    assert not allowed(env, "Bash", fill(env, cmd))
