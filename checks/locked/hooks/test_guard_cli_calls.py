"""Guard hook: how Vibe and Codex may be run from the shell (Task 0, 5 Dec 2026).

Vibe runs only with --worktree and never with --auto-approve or --yolo. Codex never runs with
--dangerously-bypass-approvals-and-sandbox, --yolo or the danger-full-access sandbox mode.
Text that only mentions either one is not a call: a search, print or git command (including its
quoted text, unless that holds `$(` or a backtick), and a quoted heredoc fed to one of them.
The hook runs as Claude Code runs it, against a throwaway project (CLAUDE_PROJECT_DIR).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / ".claude" / "hooks" / "guard_paths.py"


@pytest.fixture
def env(tmp_path):
    proj = tmp_path / "Project"
    (proj / "checks" / "locked").mkdir(parents=True)
    (proj / ".git").mkdir()
    return proj, tmp_path / "Worktrees"


def allowed(env, tool: str, command: str) -> bool:
    proj, worktrees = env
    run_env = dict(os.environ, CLAUDE_PROJECT_DIR=str(proj), ARGUS_WORKTREES=str(worktrees))
    payload = json.dumps({"tool_name": tool, "tool_input": {"command": command}}).encode()
    done = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, env=run_env, check=False)
    assert done.returncode in (0, 2), done.stderr.decode(errors="replace")  # 2 = blocked; anything else = crash
    return done.returncode == 0


# --- text that only mentions Vibe or Codex --------------------------------------------

MENTIONS = [
    'git commit -m "Fix round 1 (Vibe review findings 1 and 3)"',
    "git commit -m 'Vibe (the reviewer) found two issues'",
    'grep -n "vibe\\|Vibe" AGENTS.md',
    'grep -rn "codex --yolo\\|danger-full-access" docs',
    "cat > notes.md <<'EOF'\nVibe reviews the diff.\nvibe --yolo\ncodex --yolo\nEOF",
    "cat > notes.md <<EOF\nVibe reviews (each diff).\nEOF",
    "grep danger-full-access docker/codex/requirements.toml",
    'echo "never run codex with --yolo"',
    "git fetch C:/Worktrees/ArgusWatch-codex feat/mcp-server",
    "cd /worktrees/codex && git status",
    'git commit -m "Fix \\"Vibe\\" quoting (round 2)"',
    "cat <<<'Vibe (review) notes'",
    "git log --oneline | grep -i vibe",
]


@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
@pytest.mark.parametrize("cmd", MENTIONS)
def test_mentions_are_not_calls(env, tool, cmd):
    assert allowed(env, tool, cmd)


# --- allowed calls --------------------------------------------------------------------

CALLS = [
    "vibe --worktree feat/x --prompt-file p.md --max-turns 6",
    "vibe --version",
    'codex exec --sandbox workspace-write "build item 6"',
    'codex exec -s read-only "write the spec"',
    "docker compose exec -T codex codex exec --sandbox workspace-write task",
    "codex login --device-auth",
]


@pytest.mark.parametrize("cmd", CALLS)
def test_fenced_calls_are_allowed(env, cmd):
    assert allowed(env, "Bash", cmd)


# --- refused --------------------------------------------------------------------------

VIBE_REFUSED = [
    "vibe --prompt x",
    "vibe --worktree b --auto-approve",
    "vibe --worktree b --yolo",
    'git commit -m "$(vibe --yolo)"',
    'git commit -m "`vibe --yolo`"',
    "bash <<'EOF'\nvibe --yolo\nEOF",
    "cat <<EOF\n$(vibe --yolo)\nEOF",
    "grep x f | vibe --yolo",
    'grep "a|b" f; vibe --prompt x',
    "echo hi && vibe --auto-approve --worktree b",
    "(vibe --yolo --worktree b)",
    "grep '<<X' f\nvibe --yolo\nX",  # a quoted << opens no heredoc
    'echo \\"; vibe --yolo --worktree b',  # an escaped quote opens no string
    "printf 'vibe --yolo\\n' | sh",  # text piped into a shell runs
    "echo vibe --prompt x | bash -s",
]

CODEX_REFUSED = [
    "codex --yolo",
    'codex exec --dangerously-bypass-approvals-and-sandbox "x"',
    "codex exec -s danger-full-access x",
    "codex exec --sandbox=danger-full-access x",
    'codex -c sandbox_mode="danger-full-access" exec x',
    "codex exec -c 'sandbox_mode=\"danger-full-access\"' x",
    'docker compose exec codex sh -c "codex exec --yolo x"',
    "npx @openai/codex --yolo",
    "C:/tools/codex.exe exec --yolo x",
    '"codex" exec --yolo x',
    "echo hi && codex exec --yolo x",
    "bash <<'EOF'\ncodex exec --yolo x\nEOF",
    'git commit -m "$(codex exec --yolo x)"',
    "cmd /c codex --dangerously-bypass-approvals-and-sandbox",
    'echo "<<EOF"\ncodex exec --yolo x\nEOF',
    "echo \\'; codex --yolo",
    'echo "codex exec --yolo x" | bash',
    "Write-Output 'codex --yolo' | iex",
]


@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
@pytest.mark.parametrize("cmd", VIBE_REFUSED + CODEX_REFUSED)
def test_unfenced_calls_are_refused(env, tool, cmd):
    assert not allowed(env, tool, cmd)


def test_powershell_call_operator_is_refused(env):
    assert not allowed(env, "PowerShell", "& codex exec --yolo x")
    assert not allowed(env, "PowerShell", "& 'C:\\tools\\vibe.exe' --prompt x")
