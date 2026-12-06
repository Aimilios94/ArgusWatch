"""Contract: the caps added in fix rounds (c1 fix round 2; c2 fix rounds 1-3), each with its boundary.

backend.app.mcp.limits: MAX_CONTINUATION_BYTES = 1_048_576, MAX_RUN_CONTINUATION_BYTES = 8 * 1_048_576,
    MAX_GIT_SNAPSHOT_BYTES = 256 * 1_048_576, GIT_CALL_SECONDS = 60, MAX_COMMIT_MESSAGE_CHARS = 8_000,
    MAX_COMMIT_PATHS = 100 (all inclusive).
backend.app.mcp.results.Results(clock).save(text) -> result_id, with the caller in
    backend.app.mcp.results.calling_run (a backend.app.mcp.auth.RunClaims(role, run_id, expires_at)); a text over
    MAX_CONTINUATION_BYTES UTF-8 bytes raises backend.app.mcp.results.ResultTooLarge and is never stored; past
    MAX_RUN_CONTINUATION_BYTES per run the run's oldest results are evicted; async read_more(result_id) raises for an
    evicted result. results.MAX_CONTINUATION_BYTES is read at call time (tests lower it); over MCP an oversized
    result is one error text block "Result too large.".
git_commit refuses a message over MAX_COMMIT_MESSAGE_CHARS characters or more than MAX_COMMIT_PATHS paths before any
    git command (backend.app.mcp.git_tools.run_command). limits.MAX_GIT_SNAPSHOT_BYTES is read at call time and
    bounds everything one git call copies (git metadata and working-tree files); over it the call is one error text
    block "Repository too large.", no `.git/mcp-*` folder is left and HEAD and the index are unchanged.
"""

import subprocess

import pytest

from backend.app.mcp import git_tools, limits, results
from backend.app.mcp.auth import RunClaims

MIB = 1_048_576


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, timeout=30
    ).stdout.strip()


def make_repo(path):
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "MCP Fixture")
    git(path, "config", "user.email", "mcp-fixture@example.test")
    (path / "tracked.txt").write_text("initial line\n", encoding="utf-8", newline="\n")
    git(path, "add", "tracked.txt")
    git(path, "-c", "core.hooksPath=" + str(path / ".git" / "disabled-hooks"), "commit", "-m", "fixture baseline")
    return path


@pytest.fixture
def repo(mcp):
    return make_repo(mcp.root / "repo")


def refusal(reply):
    assert reply.is_error
    (block,) = reply.content
    return block.text


@pytest.mark.parametrize(
    "name,value",
    [
        ("MAX_CONTINUATION_BYTES", MIB),
        ("MAX_RUN_CONTINUATION_BYTES", 8 * MIB),
        ("MAX_GIT_SNAPSHOT_BYTES", 256 * MIB),
        ("GIT_CALL_SECONDS", 60),
        ("MAX_COMMIT_MESSAGE_CHARS", 8_000),
        ("MAX_COMMIT_PATHS", 100),
    ],
)
def test_exported_caps(name, value):
    assert getattr(limits, name) == value


def test_continuation_byte_cap(run, mcp):
    async def check():
        owner = await mcp.new_run()
        store = results.Results(lambda: mcp.now)
        token = results.calling_run.set(RunClaims("coder", owner.id, mcp.now + 300))
        try:
            store.save("x" * MIB)
            store.save("é" * (MIB // 2))  # exactly 1 MiB of UTF-8
            with pytest.raises(results.ResultTooLarge):
                store.save("x" * (MIB + 1))
            with pytest.raises(results.ResultTooLarge):
                store.save("é" * (MIB // 2) + "x")
            assert sum(len(entries) for entries in store.runs.values()) == 2
        finally:
            results.calling_run.reset(token)

    run(check())


def test_run_byte_cap_evicts_oldest(run, mcp):
    async def check():
        owner = await mcp.new_run()
        other = await mcp.new_run()
        store = results.Results(lambda: mcp.now)
        token = results.calling_run.set(RunClaims("coder", other.id, mcp.now + 300))
        neighbor = store.save("neighbor")
        results.calling_run.reset(token)

        token = results.calling_run.set(RunClaims("coder", owner.id, mcp.now + 300))
        try:
            ids = [store.save(str(i) * MIB) for i in range(8)]  # exactly 8 MiB: all kept
            for result_id in ids:
                await store.read_more(result_id)
            ids.append(store.save("8" * MIB))
            with pytest.raises(ValueError):
                await store.read_more(ids[0])
            for result_id in ids[1:]:
                await store.read_more(result_id)
        finally:
            results.calling_run.reset(token)

        token = results.calling_run.set(RunClaims("coder", other.id, mcp.now + 300))
        try:
            await store.read_more(neighbor)
        finally:
            results.calling_run.reset(token)

    run(check())


def test_too_large_reply_over_mcp(run, mcp, monkeypatch):
    monkeypatch.setattr(results, "MAX_CONTINUATION_BYTES", 10)
    (mcp.root / "fits.txt").write_bytes(b"0123456789")
    (mcp.root / "over.txt").write_bytes(b"0123456789A")

    async def check():
        async with mcp.active() as (client, _):
            assert (await mcp.call(client, "read_file", path="fits.txt"))["size_bytes"] == 10
            reply = await client.call_tool_mcp("read_file", {"path": "over.txt"})
            assert refusal(reply) == "Result too large."

    run(check())


@pytest.fixture
def git_calls(monkeypatch):
    calls = []
    real = git_tools.run_command

    def observe(args, **kwargs):
        calls.append(args)
        return real(args, **kwargs)

    monkeypatch.setattr(git_tools, "run_command", observe)
    return calls


def test_commit_message_cap(run, mcp, repo, git_calls):
    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            (repo / "tracked.txt").write_text("first change\n", encoding="utf-8", newline="\n")
            reply = await mcp.call(client, "git_commit", repo="repo", message="m" * 8_000, paths=["tracked.txt"])
            assert reply["object_id"] == git(repo, "rev-parse", "HEAD")
            head = git(repo, "rev-parse", "HEAD")
            (repo / "tracked.txt").write_text("second change\n", encoding="utf-8", newline="\n")
            git_calls.clear()
            arguments = {"repo": "repo", "message": "m" * 8_001, "paths": ["tracked.txt"]}
            assert (await client.call_tool_mcp("git_commit", arguments)).is_error
            assert git_calls == []
            assert git(repo, "rev-parse", "HEAD") == head

    run(check())


def test_commit_path_cap(run, mcp, repo, git_calls):
    names = [f"file{i:03d}.txt" for i in range(101)]
    for name in names:
        (repo / name).write_text(name + "\n", encoding="utf-8", newline="\n")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            reply = await mcp.call(client, "git_commit", repo="repo", message="hundred", paths=names[:100])
            assert reply["object_id"] == git(repo, "rev-parse", "HEAD")
            head = git(repo, "rev-parse", "HEAD")
            for name in names[:100]:
                (repo / name).write_text(name + " changed\n", encoding="utf-8", newline="\n")
            git_calls.clear()
            arguments = {"repo": "repo", "message": "too many", "paths": names}
            assert (await client.call_tool_mcp("git_commit", arguments)).is_error
            assert git_calls == []
            assert git(repo, "rev-parse", "HEAD") == head

    run(check())


def metadata_bytes(repo):
    return sum(path.stat().st_size for path in (repo / ".git").rglob("*") if path.is_file())


def test_snapshot_budget_refuses_cleanly(run, mcp, repo, monkeypatch):
    head = (repo / ".git" / "HEAD").read_bytes()
    index = (repo / ".git" / "index").read_bytes()
    monkeypatch.setattr(limits, "MAX_GIT_SNAPSHOT_BYTES", 1)

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            for tool, arguments in (
                ("git_status", {}),
                ("git_commit", {"message": "refused", "paths": ["tracked.txt"]}),
            ):
                (repo / "tracked.txt").write_text("changed\n", encoding="utf-8", newline="\n")
                reply = await client.call_tool_mcp(tool, {"repo": "repo", **arguments})
                assert refusal(reply) == "Repository too large."
                assert not list((repo / ".git").glob("mcp-*"))
                assert (repo / ".git" / "HEAD").read_bytes() == head
                assert (repo / ".git" / "index").read_bytes() == index

    run(check())


def test_snapshot_budget_counts_working_files(run, mcp, repo, monkeypatch):
    # Room for every git metadata file plus 64 KiB: a small change fits, a 256 KiB working file does not.
    monkeypatch.setattr(limits, "MAX_GIT_SNAPSHOT_BYTES", metadata_bytes(repo) + 64 * 1024)

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            (repo / "tracked.txt").write_text("small change\n", encoding="utf-8", newline="\n")
            reply = await mcp.call(client, "git_diff", repo="repo")
            assert reply["change_count"] == 1
            (repo / "tracked.txt").write_text("x" * (256 * 1024) + "\n", encoding="utf-8", newline="\n")
            assert refusal(await client.call_tool_mcp("git_diff", {"repo": "repo"})) == "Repository too large."
            assert not list((repo / ".git").glob("mcp-*"))

    run(check())
