"""Contract for backend.app.mcp.limits, with inclusive limits.

MIN_TOKEN_SECRET_BYTES = 32
MAX_WRITE_BYTES = MAX_READ_BYTES = MAX_SEARCH_FILE_BYTES = MAX_GIT_OUTPUT_BYTES = 1_048_576
MAX_DIR_ENTRIES = 1_000
MAX_SEARCH_FILES = 5_000
MAX_SEARCH_HITS = 200
MIN_GIT_LOG_LIMIT = 1, MAX_GIT_LOG_LIMIT = 100
MAX_NOTE_CHARS = 8_000
MAX_ACTION_CHARS = MAX_ACTION_RESULT_CHARS = MAX_QUESTION_CHARS = 2_000
MAX_CONTINUATIONS_PER_RUN = 100

list_dir returns entry_count (entries delivered), truncated, result_id. search_files returns
match_count and result_id. At each traversal or hit limit the surplus is omitted. File payloads
and captured Git output are bounded in bytes. Run-tool inputs count Unicode characters.
"""

import os
import re
from contextlib import contextmanager

import pytest
from fastmcp.exceptions import ToolError

from backend.app.mcp import file_tools, limits

MIB = 1024 * 1024


@pytest.mark.parametrize(
    "name,value",
    [
        ("MIN_TOKEN_SECRET_BYTES", 32),
        ("MAX_WRITE_BYTES", MIB),
        ("MAX_READ_BYTES", MIB),
        ("MAX_SEARCH_FILE_BYTES", MIB),
        ("MAX_GIT_OUTPUT_BYTES", MIB),
        ("MAX_DIR_ENTRIES", 1000),
        ("MAX_SEARCH_FILES", 5000),
        ("MAX_SEARCH_HITS", 200),
        ("MIN_GIT_LOG_LIMIT", 1),
        ("MAX_GIT_LOG_LIMIT", 100),
        ("MAX_NOTE_CHARS", 8000),
        ("MAX_ACTION_CHARS", 2000),
        ("MAX_ACTION_RESULT_CHARS", 2000),
        ("MAX_QUESTION_CHARS", 2000),
        ("MAX_CONTINUATIONS_PER_RUN", 100),
    ],
)
def test_exported_limits(name, value):
    assert getattr(limits, name) == value


def test_file_byte_limits(run, mcp):
    exact = "é" * (MIB // 2)
    target = mcp.root / "sample.txt"

    async def check():
        async with mcp.active() as (client, _):
            await mcp.call(client, "write_file", path=target.name, text=exact)
            assert target.read_bytes() == exact.encode()
            reply = await mcp.call(client, "read_file", path=target.name)
            assert reply["size_bytes"] == MIB
            assert "".join(await mcp.pages(client, reply["result_id"])) == exact
            with pytest.raises(ToolError):
                await client.call_tool("write_file", {"path": target.name, "text": exact + "x"})
            assert list(mcp.root.iterdir()) == [target] and target.read_bytes() == exact.encode()
            with target.open("ab") as file:
                file.write(b"x")
            denied = await client.call_tool_mcp("read_file", {"path": target.name})
            assert denied.is_error and "result_id" not in denied.model_dump_json()
            assert target.read_bytes() == exact.encode() + b"x"

    run(check())


@contextmanager
def observe_directory_budget(monkeypatch, root, limit):
    """Allow one lookahead to distinguish an exactly full directory from overflow."""
    seen = []
    real_scandir = os.scandir
    real_listdir = os.listdir

    def is_root(path):
        status = os.fstat(path) if isinstance(path, int) else os.stat(path)
        return os.path.samestat(status, root.stat())

    class Entries:
        def __init__(self, stream):
            self.stream = stream

        def __iter__(self):
            return self

        def __next__(self):
            entry = next(self.stream)
            seen.append(entry.name)
            if len(seen) > limit + 1:
                pytest.fail("directory traversal continued beyond one lookahead")
            return entry

        def close(self):
            self.stream.close()

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.close()

    def scandir(path="."):
        stream = real_scandir(path)
        return Entries(stream) if is_root(path) else stream

    def listdir(path="."):
        if is_root(path):
            pytest.fail("materialized the full directory before applying its budget")
        return real_listdir(path)

    with monkeypatch.context() as patch:
        patch.setattr(os, "scandir", scandir)
        patch.setattr(os, "listdir", listdir)
        yield


def test_directory_entry_limit(run, mcp, monkeypatch):
    for i in range(1000):
        (mcp.root / f"entry-{i:04d}").touch()

    async def check():
        async with mcp.active() as (client, _):
            for extra in range(3):
                if extra:
                    (mcp.root / f"entry-{999 + extra}").touch()
                with observe_directory_budget(monkeypatch, mcp.root, 1000):
                    reply = await mcp.call(client, "list_dir", path=".")
                assert reply["entry_count"] == 1000
                assert reply["truncated"] is bool(extra)
                data = "".join(await mcp.pages(client, reply["result_id"]))
                entries = set(re.findall(r"entry-\d{4}", data))
                assert len(entries) == 1000
                assert all((mcp.root / name).is_file() for name in entries)

    run(check())


def test_search_file_size_limit(run, mcp):
    target = mcp.root / "needle.txt"
    allowed = mcp.root / "allowed.txt"
    allowed.write_bytes(b"fixture-hit")
    target.write_bytes(b"x" * (MIB - 12) + b"\nfixture-hit")
    assert target.stat().st_size == MIB

    async def check():
        async with mcp.active() as (client, _):
            for count in (2, 1):
                if count == 1:
                    with target.open("ab") as file:
                        file.write(b"x")
                reply = await mcp.call(client, "search_files", path=".", query="fixture-hit")
                assert reply["match_count"] == count
                data = "".join(await mcp.pages(client, reply["result_id"]))
                assert allowed.name in data and (target.name in data) == (count == 2)

    run(check())


def test_search_scan_budget(run, mcp, monkeypatch):
    for i in range(5000):
        (mcp.root / f"scan-{i:04d}").write_bytes(b"fixture")
    opened = []
    real_open = file_tools.open_fenced

    def observe(root, raw, *, directory=False):
        if not directory:
            opened.append(str(raw))
        return real_open(root, raw, directory=directory)

    monkeypatch.setattr(file_tools, "open_fenced", observe)

    async def check():
        row = await mcp.new_run()
        async with mcp.server() as app, mcp.client(app, mcp.claims(row), timeout=120) as client:
            for extra in range(3):
                if extra:
                    (mcp.root / f"scan-{4999 + extra}").write_bytes(b"fixture")
                opened.clear()
                with observe_directory_budget(monkeypatch, mcp.root, 5000):
                    reply = await mcp.call(client, "search_files", path=".", query="absent")
                assert reply["match_count"] == 0
                assert len(opened) == len(set(opened)) == 5000

    run(check())


def test_search_hit_limit(run, mcp):
    target = mcp.root / "hits.txt"
    target.write_bytes(b"".join(f"fixture-hit-{i:03d}\n".encode() for i in range(200)))

    async def check():
        async with mcp.active() as (client, _):
            for over in (False, True):
                if over:
                    with target.open("ab") as file:
                        file.write(b"fixture-hit-200\n")
                reply = await mcp.call(client, "search_files", path=".", query="fixture-hit")
                assert reply["match_count"] == 200
                data = "".join(await mcp.pages(client, reply["result_id"]))
                assert len(set(re.findall(r"fixture-hit-\d{3}", data))) == 200

    run(check())
