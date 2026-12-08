"""Read Codex task token counts from the active session without copying its transcript."""

import argparse
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

if __package__:
    from . import usage
else:
    import usage


@dataclass(frozen=True)
class Sample:
    at: str
    tokens: int
    model: str
    effort: str
    limits: dict


def samples(lines):
    model = effort = usage.UNKNOWN
    for line in lines:
        try:
            row = usage.object_or_empty(json.loads(line))
        except ValueError:
            continue  # The active session can be in the middle of appending a line.
        payload = usage.object_or_empty(row.get("payload"))
        if row.get("type") == "turn_context":
            model, effort = (
                value if isinstance(value, str) and value else usage.UNKNOWN
                for value in (payload.get("model"), payload.get("effort"))
            )
        if row.get("type") != "event_msg" or payload.get("type") != "token_count":
            continue
        at = row.get("timestamp")
        counters = usage.object_or_empty(usage.object_or_empty(payload.get("info")).get("total_token_usage"))
        total, cached = counters.get("total_tokens"), counters.get("cached_input_tokens")
        if usage.reset_time(at, stored=True) is None or not (
            type(total) is int and type(cached) is int and 0 <= cached <= total
        ):
            continue
        limits = {}
        rate_limits = usage.object_or_empty(payload.get("rate_limits"))
        for key in ("primary", "secondary"):
            window = usage.object_or_empty(rate_limits.get(key))
            minutes = window.get("window_minutes")
            if type(minutes) is int and minutes in usage.WINDOWS:
                limits[usage.WINDOWS[minutes]] = {
                    "used_percentage": window.get("used_percent"),
                    "resets_at": window.get("resets_at"),
                }
        yield Sample(at, total - cached, model, effort, limits)


def measure(lines, since, until, now):
    start = end = None
    models = set()
    counter_reset = False
    for sample in samples(lines):
        if sample.at == since:
            start = sample
        elif start:
            models.add((sample.model, sample.effort))
            counter_reset = counter_reset or sample.tokens < end.tokens
        end = sample
        if sample.at == until:
            break
    if end is None or (since and start is None) or (until and end.at != until):
        raise ValueError
    if start and (counter_reset or len(models) > 1):
        raise ValueError
    windows = usage.section(end.limits, now)
    for window in usage.WINDOWS.values():
        if windows[window]["resets_at"] == usage.UNKNOWN:
            windows[window]["used_percentage"] = usage.UNKNOWN
    return {
        "since": since,
        "at": end.at,
        "tokens": end.tokens - start.tokens if start else end.tokens,
        "model": end.model,
        "effort": end.effort,
        **{name: windows[name] for name in usage.WINDOWS.values()},
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", help="start sample timestamp previously printed as 'at'")
    parser.add_argument("--until", help="end sample timestamp, defaulting to the latest sample")
    parser.add_argument(
        "--session", default=os.environ.get("CODEX_THREAD_ID"), help="defaults to the active Codex thread"
    )
    args = parser.parse_args(argv)
    try:
        session = str(UUID(args.session or ""))
        codex_home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
        paths = list((codex_home / "sessions").glob(f"*/*/*/rollout-*-{session}.jsonl"))
        if len(paths) != 1 or paths[0].resolve() != paths[0].absolute():
            raise ValueError
        with paths[0].open(encoding="utf-8") as stream:
            result = measure(stream, args.since, args.until, datetime.now(UTC))
    except (OSError, ValueError):
        print("Codex task usage unavailable.")
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
