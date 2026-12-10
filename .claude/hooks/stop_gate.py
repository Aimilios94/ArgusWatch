"""Stop hook: no "done" or "ready to merge" claim unless the check gate passed and STATUS is committed.

Claude Code runs this when the main agent is about to finish its turn. It reads `last_assistant_message`; if that
claims the work is finished (CLAIM below), the stop is allowed only when:
  1. runs/host/<HEAD>/full_gate.json records a GATE PASS for HEAD, or runs/gate/last.json (written by scripts/gate.py)
     says PASS on a clean tree of this checkout for HEAD or a commit followed only by bookkeeping (BOOKKEEPING), and
  2. nothing is uncommitted (docs/STATUS.md included; runs/ ignored).
Otherwise it blocks once with the reason; it never blocks while `stop_hook_active` is set (no loops). Every block
is logged to runs/gate/stop_blocks.log. This is a quality guard, not a security fence: if the hook itself fails,
it logs the error and allows the stop.
"""

import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

CLAIM = re.compile(
    r"\b(ready to merge|ready for review|pr is ready|task (?:is )?done|all done|done and verified)\b", re.IGNORECASE
)
BOOKKEEPING = frozenset(
    {"docs/STATUS.md", "docs/LESSONS.md", "docs/USAGE.md"}
    | {
        f"docs/learning/{name}.md"
        for name in (
            "findings",
            "skill-candidates",
            "role-notes",
            "routing",
            "process",
            "approvals",
            "seeds",
            "mcp",
            "dot",
            "alarms",
        )
    }
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=True, timeout=20
    ).stdout


def _host_passed(root: Path, head: str) -> bool:
    receipt = root / "runs" / "host" / head / "full_gate.json"
    try:
        data = json.loads(receipt.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return False
    return (
        isinstance(data, dict)
        and data.get("commit") == head
        and isinstance(data.get("line"), str)
        and data["line"].startswith("GATE PASS")
    )


def problems(root: Path) -> list[str]:
    head = _git(root, "rev-parse", "HEAD").strip()
    pending = [
        line[3:]
        for line in _git(root, "status", "--porcelain", "--untracked-files=all").splitlines()
        if not line[3:].startswith("runs/")
    ]
    if not pending and _host_passed(root, head):
        return []
    found = []
    state_file = root / "runs" / "gate" / "last.json"
    try:
        state = json.loads(state_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = None
    if not state or state.get("result") != "PASS":
        found.append("the check gate has not passed (run scripts/gate.sh; runs/gate/last.json must say PASS)")
    elif not state.get("checkout"):
        found.append("runs/gate/last.json names no checkout (old gate version); run the gate again")
    elif not _same_folder(state.get("checkout"), root):
        found.append("the last passing gate ran on another checkout; run the gate here")
    elif state.get("dirty"):
        found.append("the last gate ran on uncommitted changes; commit, then run the gate again")
    elif state.get("head") != head:
        try:
            since = _git(root, "diff", "--name-only", f"{state.get('head')}..HEAD").splitlines()
        except subprocess.CalledProcessError:
            since = ["(unknown commit)"]
        code = [path for path in since if path not in BOOKKEEPING]
        if code:
            found.append(f"files changed after the last passing gate: {', '.join(code[:5])}; run the gate again")
    if "docs/STATUS.md" in pending:
        found.append("docs/STATUS.md has uncommitted changes; commit it")
    elif pending:
        found.append(f"uncommitted changes: {', '.join(pending[:5])}; commit them (and rerun the gate if code)")
    return found


def _same_folder(recorded: str | None, root: Path) -> bool:
    if not recorded:
        return False
    return os.path.normcase(str(Path(recorded).resolve())) == os.path.normcase(str(root.resolve()))


def _log(root: Path, line: str) -> None:
    try:
        log = root / "runs" / "gate" / "stop_blocks.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8", newline="\n") as file:
            file.write(f"{datetime.now(UTC).isoformat(timespec='seconds')} {line}\n")
    except OSError:
        pass


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return 0  # unreadable hook input: allow (quality guard, not a fence)
    if not isinstance(data, dict) or data.get("stop_hook_active"):
        return 0
    message = data.get("last_assistant_message") or ""
    claim = CLAIM.search(message)
    if not claim:
        return 0
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or ".")
    try:
        found = problems(root)
    except Exception as error:  # noqa: BLE001 - a broken guard must not trap the session
        _log(root, f"hook-error {type(error).__name__}: {error}")
        return 0
    if not found:
        return 0
    reason = f'You wrote "{claim.group(0)}", but: ' + "; ".join(found) + ". Fix that, or don't claim it."
    _log(root, f"blocked claim={claim.group(0)!r} {'; '.join(found)}")
    print(json.dumps({"decision": "block", "reason": reason}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
