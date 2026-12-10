import json
from datetime import UTC, datetime

import pytest

from scripts import task_usage

START = "2026-12-08T08:50:00Z"
END = "2026-12-08T08:55:00Z"
LATER = "2026-12-08T09:00:00Z"


def event(kind, payload, at=START):
    return json.dumps({"type": kind, "timestamp": at, "payload": payload})


def count(at, total, cached):
    return event(
        "event_msg",
        {
            "type": "token_count",
            "info": {"total_token_usage": {"total_tokens": total, "cached_input_tokens": cached}},
            "rate_limits": {"secondary": {"window_minutes": 10080, "used_percent": 75, "resets_at": 1796920428}},
        },
        at,
    )


def test_task_delta_excludes_cache_and_later_usage():
    lines = [
        event("turn_context", {"model": "gpt-6.2-sol", "effort": "medium"}),
        count(START, 300, 240),
        event("event_msg", {"type": "token_count", "info": None}),
        count(END, 850, 700),
        count(LATER, 2600, 1700),
        '{"type":',
    ]
    result = task_usage.measure(lines, START, END, datetime(2026, 12, 8, tzinfo=UTC))
    assert result == {
        "since": START,
        "at": END,
        "tokens": 90,
        "model": "gpt-6.2-sol",
        "effort": "medium",
        "five_hour": {"used_percentage": "unknown", "resets_at": "unknown"},
        "seven_day": {"used_percentage": 75, "resets_at": "2026-12-10T16:33:48Z"},
    }


def test_unavailable_baseline_or_counter_reset_refuses_a_delta():
    now = datetime(2026, 12, 8, tzinfo=UTC)
    lines = [count(START, 300, 240), count(END, 70, 50)]
    with pytest.raises(ValueError):
        task_usage.measure(lines, LATER, None, now)
    with pytest.raises(ValueError):
        task_usage.measure(lines, START, END, now)


def test_cli_reads_only_the_requested_session(tmp_path, monkeypatch, capsys):
    session = "01a254d4-9171-7e42-84dc-960ae1aa11a9"
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_THREAD_ID", session)
    directory = tmp_path / "sessions" / "2026" / "12" / "08"
    directory.mkdir(parents=True)
    path = directory / f"rollout-2026-12-08T08-50-00-{session}.jsonl"
    path.write_text(count(START, 300, 240) + '\n{"partial":', encoding="utf-8", newline="\n")
    (directory / "rollout-unrelated.jsonl").write_text(count(END, 99, 0), encoding="utf-8", newline="\n")
    assert task_usage.main([]) == 0
    result = json.loads(capsys.readouterr().out)
    assert (result["at"], result["tokens"]) == (START, 60)


def test_equal_consecutive_counters_are_a_zero_token_interval():
    lines = [count(START, 300, 240), count(END, 300, 240)]
    result = task_usage.measure(lines, START, END, datetime(2026, 12, 8, tzinfo=UTC))
    assert (result["at"], result["tokens"]) == (END, 0)


def test_second_model_effort_pair_after_baseline_refuses_a_delta():
    lines = [
        event("turn_context", {"model": "gpt-6.2-sol", "effort": "medium"}),
        count(START, 300, 240),
        count(END, 400, 240),
        event("turn_context", {"model": "gpt-6.2-astra", "effort": "high"}, at=LATER),
        count(LATER, 500, 240),
    ]
    with pytest.raises(ValueError):
        task_usage.measure(lines, START, LATER, datetime(2026, 12, 8, tzinfo=UTC))


def test_cli_session_option_selects_the_transcript_among_rollouts(tmp_path, monkeypatch, capsys):
    session = "01a254d4-9171-7e42-84dc-960ae1aa11a9"
    decoy = "01a254d4-9171-7e42-84dc-960ae1aa11a8"
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))
    monkeypatch.setenv("CODEX_THREAD_ID", decoy)
    directory = tmp_path / "sessions" / "2026" / "12" / "08"
    directory.mkdir(parents=True)
    (directory / f"rollout-2026-12-08T08-50-00-{session}.jsonl").write_text(
        count(START, 300, 240) + "\n", encoding="utf-8", newline="\n"
    )
    (directory / f"rollout-2026-12-08T08-55-00-{decoy}.jsonl").write_text(
        count(END, 900, 240) + "\n", encoding="utf-8", newline="\n"
    )
    assert task_usage.main(["--session", session]) == 0
    result = json.loads(capsys.readouterr().out)
    assert (result["at"], result["tokens"]) == (START, 60)


def test_sample_with_zero_cached_tokens_counts_all_tokens():
    result = task_usage.measure([count(START, 300, 0)], None, None, datetime(2026, 12, 8, tzinfo=UTC))
    assert (result["at"], result["tokens"]) == (START, 300)
