import json

from scripts import core_events


def test_count_once(tmp_path):
    def record(operation, *, mode, success, changed=0, drift=()):
        core_events.record(
            tmp_path,
            operation=operation,
            head="a" * 40,
            mode=mode,
            success=success,
            changed=changed,
            drift=drift,
            digests={"AGENTS.md": "b" * 64},
        )

    record("1", mode="write", success=True, changed=1)
    record("2", mode="write", success=False)
    record("3", mode="check", success=True)
    record(
        "4",
        mode="check",
        success=False,
        drift=[
            {"path": "AGENTS.md", "role": "builder", "reason": "body", "pending": False},
            {"path": ".claude/commands/end-session.md", "role": "builder", "reason": "missing", "pending": True},
        ],
    )
    text = (tmp_path / "core-events.jsonl").read_text(encoding="utf-8")
    events = [json.loads(line) for line in text.splitlines()]
    assert len(events) == 4
    assert set(events[0]) == {"operation", "head", "mode", "success", "changed", "drift", "digests", "run", "utc"}
    assert events[0]["changed"] == 1
    assert core_events.summarize(events + events) == {
        "writes": 2,
        "failed_writes": 1,
        "checks": 2,
        "checks_with_drift": 1,
        "stale_files": 1,
        "owner_pending": 1,
    }
