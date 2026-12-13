"""Record and count local shared-core operations without prompt content."""

import json
import re
import subprocess
import sys
from datetime import UTC, datetime

OID = re.compile(r"[a-f0-9]{40}(?:[a-f0-9]{24})?")


def current_head(root):
    result = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"], capture_output=True, text=True, check=False)
    head = result.stdout.strip()
    return head if result.returncode == 0 and OID.fullmatch(head) else None


def record(directory, *, operation, head, mode, success, digests, changed, drift):
    event = {
        "utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "run": directory.name,
        "operation": operation,
        "head": head,
        "mode": mode,
        "success": success,
        "digests": digests,
        "changed": changed,
        "drift": drift,
    }
    directory.mkdir(parents=True, exist_ok=True)
    append(directory / "core-events.jsonl", event)


def note_failure(directory, *, run, head, operation):
    event = {
        "utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "run": run,
        "head": head,
        "operation": operation,
    }
    try:
        directory.mkdir(parents=True, exist_ok=True)
        append(directory / "core-event-failures.jsonl", event)
    except OSError:
        print("CORE instrumentation failure log unavailable.", file=sys.stderr)


def append(path, event):
    data = (json.dumps(event, sort_keys=True) + "\n").encode("utf-8")
    with path.open("ab", buffering=0) as stream:
        if stream.write(data) != len(data):
            raise OSError("Incomplete core event write.")


def summarize(events):
    counts = {"writes": 0, "failed_writes": 0, "checks": 0, "checks_with_drift": 0}
    seen, stale, pending = set(), set(), set()
    for event in events:
        key = (event["run"], event["operation"])
        if key in seen:
            continue
        seen.add(key)
        if event["mode"] == "write":
            counts["writes"] += 1
            counts["failed_writes"] += not event["success"]
        else:
            counts["checks"] += 1
            counts["checks_with_drift"] += bool(event["drift"])
        for drift in event["drift"]:
            (pending if drift["pending"] else stale).add(drift["path"])
    return counts | {"stale_files": len(stale), "owner_pending": len(pending)}
