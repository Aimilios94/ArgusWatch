"""Read Claude Code task token counts from a session transcript without copying it.

Run once at the start of a task and save the printed "at"; at the end run again with --since <at>.
"tokens" leaves out cache reads (comparable with Codex's count); "total" includes them (the USAGE "T").
Subagent transcripts in their own files are not counted; their share shows as "subagents": "n/a".
"""

import argparse
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID

PROJECT = Path.home() / ".claude" / "projects" / "c--Projects-ArgusWatch"
FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def parse_time(value):
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value)  # Python 3.11+ reads a trailing Z
    except ValueError:
        return None
    return moment if moment.tzinfo else None


def messages(lines):
    """Yield (time, id, model, counts) per assistant message, once per id (the transcript repeats them)."""
    seen = set()
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue  # The active session can be in the middle of appending a line.
        message = row.get("message") if isinstance(row, dict) else None
        if not isinstance(message, dict) or message.get("role") != "assistant":
            continue
        at, ident, counts = parse_time(row.get("timestamp")), message.get("id"), message.get("usage")
        if at is None or not isinstance(ident, str) or ident in seen or not isinstance(counts, dict):
            continue
        values = [counts.get(field, 0) for field in FIELDS]
        if not all(type(value) is int and value >= 0 for value in values):
            continue
        seen.add(ident)
        model = message.get("model")
        yield at, ident, model if isinstance(model, str) and model else "unknown", dict(zip(FIELDS, values))


def measure(lines, since=None, until=None):
    start, end = parse_time(since) if since else None, parse_time(until) if until else None
    if (since and start is None) or (until and end is None) or (start and end and end < start):
        raise ValueError
    sums, models, last = dict.fromkeys(FIELDS, 0), set(), None
    for at, _, model, counts in messages(lines):
        if (start and at <= start) or (end and at > end):
            continue
        for field in FIELDS:
            sums[field] += counts[field]
        models.add(model)
        last = at if last is None or at > last else last
    if last is None:
        raise ValueError
    return {
        "since": since,
        "at": last.isoformat().replace("+00:00", "Z"),
        "tokens": sums["input_tokens"] + sums["cache_creation_input_tokens"] + sums["output_tokens"],
        "total": sum(sums.values()),
        "models": sorted(models),
        "subagents": "n/a",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", help="start time previously printed as 'at' (messages after it count)")
    parser.add_argument("--until", help="end time, defaulting to the latest message")
    parser.add_argument("--session", help="session id; defaults to the newest transcript of this project")
    args = parser.parse_args(argv)
    try:
        if args.session:
            path = PROJECT / f"{UUID(args.session)}.jsonl"
        else:
            path = max(PROJECT.glob("*.jsonl"), key=lambda item: item.stat().st_mtime)
        if path.is_symlink():
            raise ValueError
        with path.open(encoding="utf-8") as stream:
            result = measure(stream, args.since, args.until)
    except (OSError, ValueError):
        print("Claude task usage unavailable.")
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
