"""Guard hook: the fence also covers build worktrees under C:\\Worktrees (4 Dec).

In a worktree, the file tools may not write to checks/locked/, .claude/ (except .claude/commands/,
open since 4 Dec) or .vibe/; the shell may
only read those fence folders; a test is locked from a worktree only by the exact
`git -C <root>/<name> mv [-f] checks/proposed/<f> checks/locked/<f>`, run after the user's OK.
The hook runs as Claude Code runs it: a subprocess fed the tool call as JSON. ARGUS_WORKTREES
points it at a throwaway worktree root, so nothing real is touched; works in a git-archive copy.
Tests of Windows path spellings (drive letters, mixed slashes) run only on Windows, where the hook
runs; the check gate's Linux run skips them (5 Dec: the gate runs on both systems).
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
WINDOWS_ONLY = pytest.mark.skipif(sys.platform != "win32", reason="Windows path spellings; the hook runs on Windows")


@pytest.fixture
def wt(tmp_path):
    """A fake worktree root with one worktree, 'ArgusWatch-demo', with a locked test and two proposed ones."""
    root = tmp_path / "Worktrees"
    demo = root / "ArgusWatch-demo"
    (demo / "checks" / "locked" / "nightly").mkdir(parents=True)
    (demo / LOCKED_T).write_text("def test_x(): pass\n", encoding="utf-8")
    # git mv moves single existing files only (4 Dec), so the proposed files must exist.
    (demo / "checks" / "proposed" / "nightly").mkdir(parents=True)
    for name in ("test_x.py", "test_new.py"):
        (demo / "checks" / "proposed" / "nightly" / name).write_text("def test_x(): pass\n", encoding="utf-8")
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
    [
        "checks/locked/nightly/test_x.py",
        "checks/locked/new.py",
        ".claude/hooks/guard_paths.py",
        ".claude/settings.json",
        ".claude/helpers/github_mcp_headers.py",
        ".vibe/config.toml",
    ],
)
@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_file_tools_cannot_write_worktree_fence_folders(wt, tool, rel):
    assert not allowed(wt, tool, file_path=str(wt / "ArgusWatch-demo" / rel))


@pytest.mark.parametrize(
    "rel",
    [
        "checks/proposed/nightly/test_x.py",
        "scripts/nightly_review.py",
        "docs/STATUS.md",
        ".claude/commands/end-session.md",
    ],
)
def test_file_tools_may_write_the_rest_of_a_worktree(wt, rel):
    assert allowed(wt, "Write", file_path=str(wt / "ArgusWatch-demo" / rel))


def test_file_tools_may_read_worktree_fence_folders(wt):
    assert allowed(wt, "Read", file_path=str(wt / "ArgusWatch-demo" / LOCKED_T))


def test_the_main_checkout_stays_fenced(wt):
    assert not allowed(wt, "Write", file_path=str(ROOT / LOCKED_T))


@pytest.mark.parametrize(
    "spelling",
    [
        "extended",  # \\?\C:\...: a Windows path prefix that skips normalisation
        "device",  # \\.\C:\...
        "dotdot",  # <wt>/scripts/../.claude/...
        pytest.param("mixed", marks=WINDOWS_ONLY),  # forward and back slashes mixed
    ],
)
def test_other_path_spellings_cannot_reach_a_worktree_fence_folder(wt, spelling):
    target = wt / "ArgusWatch-demo" / ".claude" / "settings.json"
    path = {
        "extended": "\\\\?\\" + str(target),
        "device": "\\\\.\\" + str(target),
        "dotdot": str(wt / "ArgusWatch-demo" / "scripts" / ".." / ".claude" / "settings.json"),
        "mixed": wt.as_posix() + "\\ArgusWatch-demo/.claude\\settings.json",
    }[spelling]
    assert not allowed(wt, "Write", file_path=path)


def test_an_extended_path_cannot_reach_the_main_checkouts_locked_folder(wt):
    assert not allowed(wt, "Write", file_path="\\\\?\\" + str(ROOT / LOCKED_T))


# --- shell: fence folders of a worktree only read ------------------------------------


def test_shell_may_read_worktree_fence_folders(wt):
    assert allowed(wt, "Bash", command=f"cat {posix(wt)}/ArgusWatch-demo/.claude/settings.json")


@pytest.mark.parametrize("folder", [".claude/hooks/guard_paths.py", ".vibe/config.toml"])
def test_shell_cannot_change_worktree_fence_folders(wt, folder):
    target = f"{posix(wt)}/ArgusWatch-demo/{folder}"
    assert not allowed(wt, "Bash", command=f"cp a.py {target}")
    assert not allowed(wt, "PowerShell", command=f'Set-Content -Path "{target}" -Value x')


def test_shell_cannot_change_fence_folders_of_a_worktree_whose_name_has_a_space(wt):
    assert not allowed(wt, "Bash", command=f'cp a.py "{posix(wt)}/my demo/.claude/settings.json"')


@pytest.mark.parametrize(
    "cmd",
    [
        "git -C {root}/ArgusWatch-demo status -- checks/locked",
        "git -C {root}/ArgusWatch-demo diff master -- checks/locked",
        "git -C {root}/ArgusWatch-demo add .claude/settings.json",
    ],
)
def test_read_only_git_with_dash_c_in_a_worktree_is_allowed(wt, cmd):
    assert allowed(wt, "Bash", command=cmd.format(root=posix(wt)))


@pytest.mark.parametrize(
    "cmd",
    [
        "git -C {root}/ArgusWatch-demo diff --output=checks/locked/nightly/test_x.py",  # --output writes a file
        "git diff --output=checks/locked/nightly/test_x.py",
        "git -C {root}/ArgusWatch-demo status -- checks/locked > checks/locked/x.txt",
    ],
)
def test_git_that_writes_is_not_read_only(wt, cmd):
    assert not allowed(wt, "Bash", command=cmd.format(root=posix(wt)))


# --- locking a test from a worktree --------------------------------------------------


def test_plain_git_mv_into_a_worktrees_locked_folder_is_allowed(wt):
    cmd = f"git -C {posix(wt)}/ArgusWatch-demo mv checks/proposed/nightly/test_new.py checks/locked/nightly/test_new.py"
    assert allowed(wt, "Bash", command=cmd)


def test_git_mv_f_over_an_existing_locked_test_in_a_worktree_is_allowed(wt):
    assert allowed(wt, "Bash", command=f"git -C {posix(wt)}/ArgusWatch-demo mv -f {PROPOSED_T} {LOCKED_T}")


@WINDOWS_ONLY  # builds the C:/ and /c/ spellings from the drive letter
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
        "git -C {backslash}\\ArgusWatch-demo mv " + PROPOSED_T + " " + LOCKED_T,  # only C:/ spelling is accepted
        "git -C {msys}/ArgusWatch-demo mv " + PROPOSED_T + " " + LOCKED_T,
    ],
)
def test_every_other_move_or_change_in_a_worktrees_locked_folder_is_blocked(wt, cmd):
    msys = "/" + wt.drive[0].lower() + wt.as_posix()[2:]  # C:/x -> /c/x, as Git Bash writes it
    assert not allowed(wt, "Bash", command=cmd.format(root=posix(wt), backslash=str(wt), msys=msys))


# --- deny rules mirror the hook --------------------------------------------------------


def test_settings_deny_the_worktree_fence_folders():
    deny = json.loads(SETTINGS.read_text(encoding="utf-8"))["permissions"]["deny"]
    for tool in ("Edit", "Write"):
        for rule in (
            "checks/locked/*/*",
            "checks/locked/**/*.*",
            ".claude/settings.json",
            ".claude/settings.local.json",
            ".claude/hooks/**",
            ".claude/helpers/**",
            ".vibe/**",
        ):
            assert f"{tool}(//c/Worktrees/*/{rule})" in deny
        # Not the broad checks/locked/**: it would refuse the hook's one allowed mkdir of a new subfolder (5 Dec).
        assert f"{tool}(//c/Worktrees/*/checks/locked/**)" not in deny
