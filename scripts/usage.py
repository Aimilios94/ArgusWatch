"""Record Claude and Codex plan-limit usage in one local JSON file."""

import argparse
import json
import math
import os
import subprocess
import sys
from contextlib import suppress
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Event, Timer

UNKNOWN = "unknown"
OUTPUT = Path(__file__).resolve().parents[1] / "runs" / "usage" / "latest.json"
APP_SERVER = ("docker", "exec", "-i", "arguswatch-codex-1", "codex", "app-server")
WINDOWS = {300: "five_hour", 10080: "seven_day"}
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


class AppServerError(Exception):
    """A fixed diagnostic safe to print on the command line."""


def object_or_empty(value):
    return value if isinstance(value, dict) else {}


def utc_text(value):
    return value.isoformat().replace("+00:00", "Z")


def reset_time(value, *, stored):
    try:
        if stored and isinstance(value, str) and value.endswith(("Z", "+00:00")) and "T" in value:
            return datetime.fromisoformat(value)
        if not stored and type(value) in (int, float):
            return EPOCH + timedelta(seconds=value)
    except (ValueError, OverflowError):
        pass
    return None


def section(data, now, *, stored=False):
    data = object_or_empty(data)
    read_at = data.get("read_at")
    if not stored:
        read_at = utc_text(now)
    elif reset_time(read_at, stored=True) is None:
        read_at = UNKNOWN
    clean = {"read_at": read_at}
    for name in WINDOWS.values():
        window = object_or_empty(data.get(name))
        percent = window.get("used_percentage")
        if type(percent) not in (int, float) or not 0 <= percent < math.inf:
            percent = UNKNOWN
        resets_at = window.get("resets_at")
        reset = reset_time(resets_at, stored=stored)
        if reset is not None and reset <= now:
            percent, reset = UNKNOWN, None
        if reset is None:
            resets_at = UNKNOWN
        elif not stored:
            resets_at = utc_text(reset)
        clean[name] = {"used_percentage": percent, "resets_at": resets_at}
    return clean


def load(stream):
    try:
        return object_or_empty(json.load(stream))
    except (OSError, ValueError, RecursionError):
        return {}


def read_usage(path, now):
    try:
        with path.open(encoding="utf-8") as stream:
            old = load(stream)
    except OSError:
        old = {}
    return {name: section(old.get(name), now, stored=True) for name in ("claude", "codex")}


def write_usage(path, usage):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", newline="\n", delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(usage, stream)
            stream.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def display(data):
    def percent(name):
        value = data[name]["used_percentage"]
        if value == UNKNOWN:
            return "?"
        return f"{value:g}%" if isinstance(value, float) and value else f"{value or 0}%"

    return f"5h {percent('five_hour')} | 7d {percent('seven_day')}"


def rpc(process, message):
    process.stdin.write(json.dumps(message).encode("utf-8") + b"\n")
    process.stdin.flush()
    if "id" not in message:
        return None
    for line in process.stdout:
        try:
            reply = object_or_empty(json.loads(line))
        except (ValueError, RecursionError):
            continue
        if type(reply.get("id")) is int and reply["id"] == message["id"]:
            if "error" in reply or "result" not in reply:
                raise AppServerError("app-server returned an error")
            return reply["result"]
    raise OSError("app-server closed the connection")


def query_codex(command, timeout):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        expired = Event()

        def stop():
            with suppress(ProcessLookupError):
                process.kill()

        def expire():
            expired.set()
            stop()

        timer = Timer(timeout, expire)
        timer.start()
        try:
            client = {"name": "arguswatch-usage", "version": "1"}
            rpc(process, {"method": "initialize", "id": 1, "params": {"clientInfo": client}})
            rpc(process, {"method": "initialized"})
            result = rpc(process, {"method": "account/rateLimits/read", "id": 2})
        finally:
            timer.cancel()
            stop()
            timer.join()
            if expired.is_set():
                raise AppServerError("app-server timed out")
    return result


def codex_windows(result):
    result = object_or_empty(result)
    by_id = object_or_empty(result.get("rateLimitsByLimitId"))
    limits = by_id.get("codex", result.get("rateLimits"))
    if not isinstance(limits, dict) or not {"primary", "secondary"} & limits.keys():
        raise AppServerError("invalid rate limits response")
    windows = {}
    for key in ("primary", "secondary"):
        window = limits.get(key)
        if window is None:
            continue
        if not isinstance(window, dict):
            raise AppServerError("invalid rate limits response")
        duration = window.get("windowDurationMins")
        if type(duration) is int and duration in WINDOWS:
            windows[WINDOWS[duration]] = {
                "used_percentage": window.get("usedPercent"),
                "resets_at": window.get("resetsAt"),
            }
    return windows


def collect_codex(command, timeout):
    try:
        return codex_windows(query_codex(command, timeout)), None
    except AppServerError as exc:
        return {}, str(exc)
    except OSError:
        return {}, "app-server unavailable"


def main(argv=None, *, output=OUTPUT, command=APP_SERVER, timeout=30):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("statusline", "codex"))
    is_codex = parser.parse_args(argv).source == "codex"
    if is_codex:
        name, prefix = "codex", "codex: "
        limits, error = collect_codex(command, timeout)
    else:
        name, prefix = "claude", ""
        limits, error = load(sys.stdin).get("rate_limits"), None
    now = datetime.now(UTC)
    usage = read_usage(output, now)
    previous = usage[name]
    if isinstance(limits, dict):
        usage[name] = section(limits, now)
    try:
        write_usage(output, usage)
    except OSError:
        usage[name] = previous
        if is_codex:
            error = "could not write usage file"
    if error:
        print(f"{prefix}{error}", file=sys.stderr)
        return 1
    print(f"{prefix}{display(usage[name])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
