import io
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import monotonic
from unittest.mock import Mock

import pytest

from scripts import usage

NOW = datetime(2026, 12, 7, 19, tzinfo=UTC)
READ_AT = "2026-12-07T19:00:00Z"
FUTURE = "2026-12-07T20:00:00Z"
FUTURE_EPOCH = 1796673600
UNKNOWN_WINDOW = {"used_percentage": "unknown", "resets_at": "unknown"}
UNKNOWN_SECTION = {"read_at": "unknown", "five_hour": UNKNOWN_WINDOW, "seven_day": UNKNOWN_WINDOW}
CLAUDE = {
    "read_at": "2026-12-07T18:00:00Z",
    "five_hour": {"used_percentage": 12, "resets_at": FUTURE},
    "seven_day": UNKNOWN_WINDOW,
}


@pytest.fixture
def output(tmp_path, monkeypatch):
    class FrozenDateTime(datetime):
        @classmethod
        def now(cls, tz):
            return NOW.astimezone(tz)

    monkeypatch.setattr(usage, "datetime", FrozenDateTime)
    return tmp_path / "nested" / "latest.json"


def store(output, content):
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(content), encoding="utf-8", newline="\n")


def read(output):
    return json.loads(output.read_text(encoding="utf-8"))


def statusline(output, monkeypatch, raw):
    status_input = io.StringIO(raw)
    monkeypatch.setattr(sys, "stdin", status_input)
    assert usage.main(["statusline"], output=output) == 0


def test_statusline_replaces_only_claude(output, monkeypatch, capsys):
    store(output, {"claude": CLAUDE, "codex": CLAUDE})
    statusline(
        output,
        monkeypatch,
        json.dumps(
            {
                "accountId": "private",
                "rate_limits": {
                    "five_hour": {"used_percentage": 0, "resets_at": FUTURE_EPOCH, "accountId": "private"},
                    "extra_window": {"used_percentage": 50},
                },
            }
        ),
    )
    assert read(output) == {
        "claude": {
            "read_at": READ_AT,
            "five_hour": {"used_percentage": 0, "resets_at": FUTURE},
            "seven_day": UNKNOWN_WINDOW,
        },
        "codex": CLAUDE,
    }
    assert capsys.readouterr() == ("5h 0% | 7d ?\n", "")


@pytest.mark.parametrize("raw", ["{}", "[]", "null", "{bad", '{"rate_limits":null}', '{"rate_limits":[]}'])
def test_statusline_keeps_stored_values_without_limits(output, monkeypatch, capsys, raw):
    store(output, {"claude": CLAUDE})
    statusline(output, monkeypatch, raw)
    assert read(output) == {"claude": CLAUDE, "codex": UNKNOWN_SECTION}
    assert capsys.readouterr() == ("5h 12% | 7d ?\n", "")


def test_statusline_empty_limits_replaces_old_windows(output, monkeypatch, capsys):
    store(output, {"claude": CLAUDE})
    statusline(output, monkeypatch, '{"rate_limits":{}}')
    assert read(output)["claude"] == {**UNKNOWN_SECTION, "read_at": READ_AT}
    assert capsys.readouterr() == ("5h ? | 7d ?\n", "")


def test_statusline_preserves_valid_timestamp_precision(output, monkeypatch):
    saved = {
        "read_at": "2026-12-07T18:00:00.123Z",
        "five_hour": {"used_percentage": 12, "resets_at": "2026-12-07T20:00:00.456+00:00"},
        "seven_day": UNKNOWN_WINDOW,
    }
    store(output, {"claude": saved})
    statusline(output, monkeypatch, "{}")
    assert read(output)["claude"] == saved


@pytest.mark.parametrize("percent", [None, "0", True, False, [], {}, -1, float("nan"), float("inf"), -float("inf")])
def test_invalid_percentage_keeps_valid_reset(output, monkeypatch, percent):
    limits = {"five_hour": {"used_percentage": percent, "resets_at": FUTURE_EPOCH}}
    statusline(output, monkeypatch, json.dumps({"rate_limits": limits}))
    assert read(output)["claude"]["five_hour"] == {"used_percentage": "unknown", "resets_at": FUTURE}


@pytest.mark.parametrize("reset", [None, "1796673600", True, {}, float("inf"), float("nan"), 10**30])
def test_invalid_reset_keeps_valid_percentage(output, monkeypatch, reset):
    limits = {"seven_day": {"used_percentage": 12.5, "resets_at": reset}}
    statusline(output, monkeypatch, json.dumps({"rate_limits": limits}))
    assert read(output)["claude"]["seven_day"] == {"used_percentage": 12.5, "resets_at": "unknown"}


def test_expiration_applies_to_new_and_carried_windows(output, monkeypatch):
    old = {**CLAUDE, "seven_day": {"used_percentage": 20, "resets_at": READ_AT}}
    store(output, {"codex": old})
    limits = {
        "five_hour": {"used_percentage": 12, "resets_at": NOW.timestamp()},
        "seven_day": {"used_percentage": 54, "resets_at": -1},
    }
    statusline(output, monkeypatch, json.dumps({"rate_limits": limits}))
    assert read(output) == {"claude": {**UNKNOWN_SECTION, "read_at": READ_AT}, "codex": CLAUDE}


@pytest.mark.parametrize("contents", [None, "corrupt", "[]", "null", "\udcff", "unreadable"])
def test_statusline_recovers_from_bad_old_file(output, monkeypatch, capsys, contents):
    output.parent.mkdir()
    if contents == "\udcff":
        output.write_bytes(b"\xff")
    elif contents == "unreadable":
        original_open = Path.open

        def fail_read_once(path, *args, **kwargs):
            if path == output:
                monkeypatch.setattr(Path, "open", original_open)
                raise PermissionError
            return original_open(path, *args, **kwargs)

        monkeypatch.setattr(Path, "open", fail_read_once)
    elif contents is not None:
        output.write_text(contents, encoding="utf-8", newline="\n")
    statusline(output, monkeypatch, "{}")
    assert read(output) == {"claude": UNKNOWN_SECTION, "codex": UNKNOWN_SECTION}
    assert capsys.readouterr() == ("5h ? | 7d ?\n", "")


def test_old_file_fields_are_sanitized(output, monkeypatch):
    store(
        output,
        {
            "claude": {
                "read_at": ["private"],
                "five_hour": {"used_percentage": True, "resets_at": FUTURE_EPOCH, "accountId": "private"},
                "seven_day": [54, FUTURE],
                "accountId": "private",
            },
            "codex": "private",
            "accountId": "private",
        },
    )
    statusline(output, monkeypatch, "{}")
    assert read(output) == {"claude": UNKNOWN_SECTION, "codex": UNKNOWN_SECTION}


def test_atomic_replace_and_write_error(output, monkeypatch, capsys):
    store(output, {"claude": CLAUDE})

    def fail_replace(source, target):
        assert target == output
        assert Path(source).parent == target.parent
        assert Path(source) != target
        assert Path(source).read_bytes().endswith(b"\n")
        assert read(Path(source))["claude"]["read_at"] == READ_AT
        assert read(target)["claude"] == CLAUDE
        raise PermissionError("private path")

    monkeypatch.setattr(usage.os, "replace", fail_replace)
    statusline(output, monkeypatch, '{"rate_limits":{}}')
    assert list(output.parent.iterdir()) == [output]
    assert read(output)["claude"] == CLAUDE
    assert capsys.readouterr() == ("5h 12% | 7d ?\n", "")


@pytest.fixture
def app_server(tmp_path):
    server = tmp_path / "fake_server.py"
    server.write_text(
        """\
import json
import sys
import threading
from pathlib import Path

mode, response = sys.argv[1:]
if mode == "down":
    sys.stderr.write("private account data")
    sys.exit(1)

assert json.loads(sys.stdin.readline()) == {
    "method": "initialize",
    "id": 1,
    "params": {"clientInfo": {"name": "arguswatch-usage", "version": "1"}},
}
if mode == "init_error":
    print('{"id":1,"error":{"message":"private account data"}}', flush=True)
    sys.exit()
print('{"method":"notification","params":{"accountId":"private"}}')
print('{"id":2,"result":"unrelated to initialization"}')
print('{"id":1,"result":{}}', flush=True)
assert json.loads(sys.stdin.readline()) == {"method": "initialized"}
assert json.loads(sys.stdin.readline()) == {"method": "account/rateLimits/read", "id": 2}

extra_input = threading.Event()
def monitor_input():
    sys.stdin.readline()
    extra_input.set()

threading.Thread(target=monitor_input, daemon=True).start()
assert not extra_input.wait(0.05), "stdin closed early or received an extra message"
if mode != "timeout":
    print("non-JSON output with private account data")
    print('{"method":"notification","params":{"accountId":"private"}}')
    print(response, flush=True)
threading.Event().wait(10)
Path(__file__).with_suffix(".exited").touch()
""",
        encoding="utf-8",
        newline="\n",
    )

    def command(reply=None, *, mode="normal"):
        return [sys.executable, str(server), mode, json.dumps(reply)]

    return command


def test_codex_preferred_snapshot_maps_by_duration(output, app_server, capsys, monkeypatch, tmp_path):
    store(output, {"claude": CLAUDE})
    preferred = {
        "accountId": "private",
        "primary": {"usedPercent": 54, "windowDurationMins": 10080, "resetsAt": FUTURE_EPOCH},
        "secondary": {"usedPercent": 0, "windowDurationMins": 300, "resetsAt": None},
    }
    reply = {
        "id": 2,
        "result": {
            "accountId": "private",
            "rateLimits": {"primary": {"usedPercent": 100, "windowDurationMins": 300}},
            "rateLimitsByLimitId": {"codex": preferred},
        },
    }
    processes = []
    popen = usage.subprocess.Popen

    def track_process(*args, **kwargs):
        process = popen(*args, **kwargs)
        process.stdin.write = Mock(wraps=process.stdin.write)
        processes.append(process)
        return process

    monkeypatch.setattr(usage.subprocess, "Popen", track_process)
    assert usage.main(["codex"], output=output, command=app_server(reply), timeout=3) == 0
    assert len(processes) == 1
    assert processes[0].poll() is not None
    assert processes[0].stdin.closed and processes[0].stdout.closed
    sent_methods = [json.loads(call.args[0])["method"] for call in processes[0].stdin.write.call_args_list]
    assert sent_methods == ["initialize", "initialized", "account/rateLimits/read"]
    assert not (tmp_path / "fake_server.exited").exists()
    assert read(output) == {
        "claude": CLAUDE,
        "codex": {
            "read_at": READ_AT,
            "five_hour": {"used_percentage": 0, "resets_at": "unknown"},
            "seven_day": {"used_percentage": 54, "resets_at": FUTURE},
        },
    }
    assert capsys.readouterr() == ("codex: 5h 0% | 7d 54%\n", "")


@pytest.mark.parametrize("ignored", [None, {"usedPercent": 100}, {"windowDurationMins": 60, "usedPercent": 100}])
def test_codex_fallback_and_ignored_windows(output, app_server, capsys, ignored):
    reply = {
        "id": 2,
        "result": {
            "rateLimits": {"primary": {"usedPercent": 100, "windowDurationMins": 10080}, "secondary": ignored},
            "rateLimitsByLimitId": {"another": {"primary": None}},
        },
    }
    assert usage.main(["codex"], output=output, command=app_server(reply), timeout=3) == 0
    assert read(output)["codex"] == {
        "read_at": READ_AT,
        "five_hour": UNKNOWN_WINDOW,
        "seven_day": {"used_percentage": 100, "resets_at": "unknown"},
    }
    assert capsys.readouterr() == ("codex: 5h ? | 7d 100%\n", "")


@pytest.mark.parametrize(
    ("mode", "reply", "reason"),
    [
        ("down", None, "app-server unavailable"),
        ("init_error", None, "app-server returned an error"),
        ("normal", {"id": 2, "error": {"message": "private account data"}}, "app-server returned an error"),
        ("normal", {"id": 2, "result": {}}, "invalid rate limits response"),
        ("normal", {"id": 2, "result": {"rateLimits": []}}, "invalid rate limits response"),
        ("normal", {"id": 2, "result": {"rateLimits": {"primary": "private"}}}, "invalid rate limits response"),
        ("timeout", None, "app-server timed out"),
        ("missing", None, "app-server unavailable"),
    ],
)
def test_codex_failure_clears_its_section(output, app_server, capfd, mode, reply, reason):
    store(output, {"claude": CLAUDE, "codex": CLAUDE})
    command = [str(output.parent / "missing")] if mode == "missing" else app_server(reply, mode=mode)
    timeout = 0.3 if mode == "timeout" else 3
    started = monotonic()
    assert usage.main(["codex"], output=output, command=command, timeout=timeout) == 1
    if mode == "timeout":
        assert monotonic() - started < 3
    assert read(output) == {"claude": CLAUDE, "codex": {**UNKNOWN_SECTION, "read_at": READ_AT}}
    assert capfd.readouterr() == ("", f"codex: {reason}\n")


def test_codex_write_failure_returns_error(output, app_server, monkeypatch, capsys):
    saved = {"claude": CLAUDE, "codex": CLAUDE}
    store(output, saved)
    reply = {"id": 2, "result": {"rateLimits": {"primary": {"usedPercent": 54, "windowDurationMins": 300}}}}

    def fail_replace(source, target):
        raise PermissionError("private path")

    monkeypatch.setattr(usage.os, "replace", fail_replace)
    assert usage.main(["codex"], output=output, command=app_server(reply), timeout=3) == 1
    assert read(output) == saved
    assert capsys.readouterr() == ("", "codex: could not write usage file\n")


def test_defaults_follow_script_path():
    assert usage.OUTPUT == Path(usage.__file__).resolve().parents[1] / "runs" / "usage" / "latest.json"
    assert usage.APP_SERVER == ("docker", "exec", "-i", "arguswatch-codex-1", "codex", "app-server")
