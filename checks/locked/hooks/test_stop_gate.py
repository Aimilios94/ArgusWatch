"""Contract: .claude/hooks/stop_gate.py, the Stop hook (PLAN v2 point 24).

stdin: Claude Code's Stop input (JSON) with `last_assistant_message` and `stop_hook_active`. A final message that
claims finished work ("ready to merge", "ready for review", "PR is ready", "task done", "all done", "done and
verified", any case) is blocked with stdout {"decision": "block", "reason": ...} unless runs/gate/last.json says
PASS on a clean tree of this same checkout (`checkout` field) for HEAD (or for an older commit after which only
docs/STATUS.md, docs/LESSONS.md, docs/USAGE.md or the ten docs/learning/*.md harvest files (seeds.md, mcp.md,
dot.md and alarms.md included) changed; the expertise guides are not bookkeeping) and nothing is uncommitted (runs/
ignored). Never blocks while stop_hook_active;
unreadable input is allowed. The project folder is $CLAUDE_PROJECT_DIR. STOP_GATE_HOOK overrides the hook path (for
testing a staged copy).
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = Path(os.environ.get("STOP_GATE_HOOK", ROOT / ".claude" / "hooks" / "stop_gate.py"))
CLAIM = "All tests pass; the PR is ready to merge."


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "project"
    (repo / "docs").mkdir(parents=True)
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "t@example.invalid")
    git(repo, "config", "user.name", "t")
    (repo / ".gitignore").write_text("runs/\n", encoding="utf-8")
    (repo / "docs" / "STATUS.md").write_text("status\n", encoding="utf-8")
    (repo / "app.py").write_text("x = 1\n", encoding="utf-8")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "init")
    return repo


def gate(repo, result="PASS", *, head=None, dirty=False, checkout=None):
    state = repo / "runs" / "gate"
    state.mkdir(parents=True, exist_ok=True)
    payload = {
        "result": result,
        "head": head or git(repo, "rev-parse", "HEAD"),
        "dirty": dirty,
        "checkout": (checkout or repo).as_posix(),
    }
    (state / "last.json").write_text(json.dumps(payload), encoding="utf-8")


def commit(repo, path, text):
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text, encoding="utf-8")
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", f"change {path}")


def stop(repo, message=CLAIM, *, active=False):
    payload = {"hook_event_name": "Stop", "stop_hook_active": active, "last_assistant_message": message}
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    proc = subprocess.run(
        [sys.executable, str(HOOK)],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout) if proc.stdout.strip() else None


def blocked(reply):
    return reply is not None and reply.get("decision") == "block" and reply.get("reason")


def test_no_claim_is_never_blocked(repo):
    assert stop(repo, "Fix round 2 is running; next the gate.") is None


@pytest.mark.parametrize(
    "message",
    [
        "Ready to merge.",
        "PR is ready",
        "Task done.",
        "task is done",
        "All done",
        "Done and verified",
        "READY FOR REVIEW",
    ],
)
def test_claims_without_a_gate_are_blocked(repo, message):
    reply = stop(repo, message)
    assert blocked(reply)
    assert (repo / "runs" / "gate" / "stop_blocks.log").read_text(encoding="utf-8").strip()


def test_passing_gate_and_committed_status_allow(repo):
    gate(repo)
    assert stop(repo) is None


@pytest.mark.parametrize("result", ["FAIL", "PARTIAL"])
def test_gate_must_be_a_full_pass(repo, result):
    gate(repo, result)
    assert blocked(stop(repo))


def test_dirty_gate_blocks(repo):
    gate(repo, dirty=True)
    assert blocked(stop(repo))


def test_uncommitted_status_blocks(repo):
    gate(repo)
    (repo / "docs" / "STATUS.md").write_text("changed\n", encoding="utf-8")
    assert blocked(stop(repo))


def test_bookkeeping_commits_after_the_gate_allow(repo):
    gate(repo)
    commit(repo, "docs/STATUS.md", "after the gate\n")
    commit(repo, "docs/learning/findings.md", "row\n")
    commit(repo, "docs/learning/seeds.md", "row\n")
    commit(repo, "docs/learning/mcp.md", "row\n")
    commit(repo, "docs/learning/dot.md", "row\n")
    commit(repo, "docs/learning/alarms.md", "row\n")
    commit(repo, "docs/USAGE.md", "row\n")
    assert stop(repo) is None


def test_code_commits_after_the_gate_block(repo):
    gate(repo)
    commit(repo, "app.py", "x = 2\n")
    reply = stop(repo)
    assert blocked(reply) and "app.py" in reply["reason"]


def test_unknown_gate_commit_blocks(repo):
    gate(repo, head="0" * 40)
    assert blocked(stop(repo))


def test_never_blocks_twice(repo):
    assert stop(repo, active=True) is None


@pytest.mark.parametrize("change", ["modified", "untracked"])
def test_changes_after_a_clean_gate_block(repo, change):
    gate(repo)
    if change == "modified":
        (repo / "app.py").write_text("x = 3\n", encoding="utf-8")
    else:
        (repo / "new.py").write_text("y = 1\n", encoding="utf-8")
    assert blocked(stop(repo))


def test_gate_runs_folder_is_not_a_change(repo):
    gate(repo)
    (repo / "runs" / "gate" / "gate_failures.md").write_text("# none\n", encoding="utf-8")
    assert stop(repo) is None


def test_gate_from_another_checkout_blocks(repo, tmp_path):
    gate(repo, checkout=tmp_path / "other-checkout")
    reply = stop(repo)
    assert blocked(reply) and "checkout" in reply["reason"]


def test_expertise_guides_are_not_bookkeeping(repo):
    gate(repo)
    commit(repo, "docs/learning/expertise/codex.md", "changed guide\n")
    assert blocked(stop(repo))


@pytest.mark.parametrize("raw", ["not json", "[1, 2]", ""])
def test_unreadable_input_is_allowed(repo, raw):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
    proc = subprocess.run(
        [sys.executable, str(HOOK)], input=raw, capture_output=True, text=True, env=env, timeout=60, check=False
    )
    assert proc.returncode == 0 and not proc.stdout.strip()
