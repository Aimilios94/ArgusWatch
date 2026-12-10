"""T3: per-task Claude token counts from a session transcript (real start and end, n/a when unknown)."""

import json

import pytest

from scripts import claude_task_usage as usage

T1, T2, T3 = "2026-12-10T08:00:00.000Z", "2026-12-10T08:05:00.000Z", "2026-12-10T08:10:00.000Z"


def reply(at, ident, model="claude-opus-5-5", read=1000, created=100, inp=2, out=50):
    return json.dumps(
        {
            "timestamp": at,
            "message": {
                "id": ident,
                "role": "assistant",
                "model": model,
                "usage": {
                    "input_tokens": inp,
                    "cache_creation_input_tokens": created,
                    "cache_read_input_tokens": read,
                    "output_tokens": out,
                },
            },
        }
    )


def test_counts_each_message_once_and_splits_cache_reads():
    lines = [reply(T1, "a"), reply(T1, "a"), reply(T2, "b", out=10)]
    result = usage.measure(lines)
    assert result["tokens"] == (2 + 100 + 50) + (2 + 100 + 10)
    assert result["total"] == result["tokens"] + 2000
    assert result["at"] == "2026-12-10T08:05:00Z" and result["models"] == ["claude-opus-5-5"]
    assert result["subagents"] == "n/a"


def test_since_and_until_bound_the_task():
    lines = [reply(T1, "a"), reply(T2, "b", model="claude-sonnet-5-5"), reply(T3, "c")]
    result = usage.measure(lines, since="2026-12-10T08:00:00Z", until="2026-12-10T08:05:00Z")
    assert result["tokens"] == 152 and result["models"] == ["claude-sonnet-5-5"]
    assert result["since"] == "2026-12-10T08:00:00Z" and result["at"] == "2026-12-10T08:05:00Z"


def test_skips_partial_user_and_malformed_rows():
    lines = [
        '{"timestamp": "2026-12-10T08:00:00Z", "message": {"id": "x"',
        json.dumps({"timestamp": T1, "message": {"id": "u", "role": "user", "usage": {"input_tokens": 9}}}),
        reply("not a time", "t"),
        reply(T1, "neg", inp=-1),
        reply("2026-12-10T08:00:00", "naive"),
        "[]",
        reply(T2, "ok"),
    ]
    assert usage.measure(lines)["tokens"] == 152


@pytest.mark.parametrize(
    ("since", "until"),
    [
        ("yesterday", None),
        (None, "2026-12-10T08:00:00"),
        ("2026-12-10T08:10:00Z", "2026-12-10T08:00:00Z"),
        ("2026-12-10T08:10:00Z", None),
    ],
)
def test_unknown_bounds_or_an_empty_window_fail(since, until):
    with pytest.raises(ValueError):
        usage.measure([reply(T1, "a"), reply(T2, "b")], since=since, until=until)


def test_main_reports_unavailable_without_a_transcript(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(usage, "PROJECT", tmp_path)
    assert usage.main([]) == 1
    assert capsys.readouterr().out.strip() == "Claude task usage unavailable."
    (tmp_path / "1b4e28ba-2fa1-11d2-883f-0016d3cca427.jsonl").write_text(
        reply(T1, "a") + "\n", encoding="utf-8", newline="\n"
    )
    assert usage.main(["--session", "1b4e28ba-2fa1-11d2-883f-0016d3cca427"]) == 0
    assert json.loads(capsys.readouterr().out)["tokens"] == 152
    assert usage.main(["--session", "../escape"]) == 1


def test_window_lists_both_models_in_sorted_order():
    lines = [reply(T1, "a", model="claude-sonnet-5-5"), reply(T2, "b"), reply(T3, "c")]
    result = usage.measure(lines, since="2026-12-10T07:55:00Z", until=T2)
    assert result["models"] == ["claude-opus-5-5", "claude-sonnet-5-5"]


def test_cli_applies_both_window_bounds(tmp_path, monkeypatch, capsys):
    session = "1b4e28ba-2fa1-11d2-883f-0016d3cca427"
    monkeypatch.setattr(usage, "PROJECT", tmp_path)
    (tmp_path / f"{session}.jsonl").write_text(
        "\n".join([reply(T1, "a"), reply(T2, "b", out=10), reply(T3, "c")]) + "\n",
        encoding="utf-8",
        newline="\n",
    )

    assert usage.main(["--session", session, "--since", T1, "--until", T2]) == 0

    result = json.loads(capsys.readouterr().out)
    assert (result["since"], result["at"], result["tokens"]) == (T1, "2026-12-10T08:05:00Z", 112)
