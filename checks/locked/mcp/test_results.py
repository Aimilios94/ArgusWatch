"""Contract:
backend.app.hooks.result_limit.check_result(result: fastmcp.tools.base.ToolResult, *,
    save_overflow: Callable[[ToolResult], str], limit: int = 4_000) -> ToolResult.
The MCP result envelope is mcp_types.CallToolResult and its compact alias JSON
    (model_dump_json(by_alias=True, exclude_none=True)) is the counted representation.
backend.app.mcp.results.check_result is the call-site binding of this checker.
fastmcp.Client.call_tool_mcp(name, arguments) returns the MCP envelope without
    raising ToolError. Shared fixture tools read_file(path: str) -> result_id;
    read_more(result_id: str, section: int = 0) -> quoted_data and optional next_section.
    Fixed fail-closed MCP tool error is one text block, "Tool result unavailable.".
"""

import json
from uuid import uuid4

import pytest
from fastmcp.exceptions import ToolError
from fastmcp.tools.base import ToolResult
from fastmcp.tools.function_tool import FunctionTool
from mcp_types import CallToolResult, ImageContent, TextContent

from backend.app.hooks.result_limit import check_result
from backend.app.mcp import results


def serialized(result):
    return result.model_dump_json(by_alias=True, exclude_none=True)


def test_at_limit():
    def refuse_overflow(result):
        pytest.fail("an exactly-at-limit result overflowed")

    empty = CallToolResult(content=[TextContent(type="text", text="")])
    data = "é" * (4000 - len(serialized(empty)))
    result = ToolResult(content=[TextContent(type="text", text=data)])
    original = CallToolResult(content=result.content)
    assert len(serialized(original)) == 4000
    delivered = check_result(result, save_overflow=refuse_overflow)
    assert delivered == result


def page_before_next(reply, original):
    assert not reply.is_error
    assert len(serialized(reply)) <= 4000
    assert reply.structured_content is None
    assert reply.meta is None
    assert len(reply.content) == 1
    page = json.loads(reply.content[0].text)
    assert page["quoted_data"]
    assert original.startswith(page["quoted_data"])
    return page


def test_truncates_with_pointer(run, mcp):
    original = 'outside text "quoted" \\ ' * 600
    (mcp.root / "long.txt").write_text(original, encoding="utf-8")
    overflow = []

    def store(result):
        overflow.append(result)
        return "fixture-overflow-id"

    incoming = ToolResult(content=[TextContent(type="text", text=json.dumps({"quoted_data": original}))])
    checked = check_result(incoming, save_overflow=store)
    outgoing = CallToolResult(content=checked.content, structured_content=checked.structured_content, meta=checked.meta)
    assert len(overflow) == 1
    assert len(serialized(outgoing)) <= 4000
    assert json.loads(checked.content[0].text)["result_id"] == "fixture-overflow-id"

    async def check():
        async with mcp.active() as (client, _):
            reply = await client.call_tool_mcp("read_file", {"path": "long.txt"})
            assert len(serialized(reply)) <= 4000
            assert original not in serialized(reply)
            assert reply.structured_content is None
            assert reply.meta is None
            pointer = json.loads(reply.content[0].text)["result_id"]
            more = await client.call_tool_mcp("read_more", {"result_id": pointer})
            page_before_next(more, original)

    run(check())


def test_checker_crash_blocks_result(run, mcp, monkeypatch):
    canary = "synthetic-checker-canary"
    (mcp.root / "sample.txt").write_text(canary, encoding="utf-8")

    def broken(*args, **kwargs):
        raise RuntimeError(canary)

    async def check():
        async with mcp.active() as (client, _):
            pointer = (await mcp.call(client, "read_file", path="sample.txt"))["result_id"]
            page = await mcp.call(client, "read_more", result_id=pointer)
            control_matches = page["quoted_data"] == canary
            assert control_matches
            monkeypatch.setattr(results, "check_result", broken)
            reply = await client.call_tool_mcp("read_more", {"result_id": pointer})
            leaked = canary in serialized(reply)
            assert not leaked
            assert reply.is_error
            assert reply.content == [TextContent(type="text", text="Tool result unavailable.")]
            assert reply.structured_content is None
            assert reply.meta is None

    run(check())


def test_pointer_run_scope(run, mcp):
    canary = "pointer-private-" + uuid4().hex
    (mcp.root / "sample.txt").write_text(canary, encoding="utf-8")

    async def check():
        first = await mcp.new_run()
        second = await mcp.new_run()
        owner_token = mcp.sign(mcp.claims(first))
        async with mcp.server(start_lifespan=True) as app, mcp.http_client(app, owner_token) as client:
            pointer = (await mcp.call(client, "read_file", path="sample.txt"))["result_id"]
            assert canary not in pointer
            assert (await mcp.call(client, "read_more", result_id=pointer))["quoted_data"] == canary

            async def denied(token):
                response = await mcp.raw(
                    app, token, "tools/call", {"name": "read_more", "arguments": {"result_id": pointer}}
                )
                assert response.status_code == 200
                wire = response.json()
                assert "error" in wire or wire["result"]["isError"]
                assert canary not in response.text

            await denied(mcp.sign(mcp.claims(second)))
            await mcp.store.update_run(first.id, role="reviewer")
            reviewer_token = mcp.sign(mcp.claims(first, "reviewer"))
            async with mcp.http_client(app, reviewer_token) as rebound:
                own_pointer = (await mcp.call(rebound, "read_file", path="sample.txt"))["result_id"]
                assert (await mcp.call(rebound, "read_more", result_id=own_pointer))["quoted_data"] == canary
                await denied(reviewer_token)
            await mcp.store.update_run(first.id, role="coder")
            await first.finish("done")
            with pytest.raises(ToolError):
                await client.call_tool("read_more", {"result_id": pointer})

    run(check())


@pytest.mark.parametrize("single_line", [False, True])
def test_read_more_is_capped(run, mcp, single_line):
    original = "".join(f'outside line {index:04d} café "quoted"\n' for index in range(500))
    if single_line:
        original = original.replace("\n", "")
    (mcp.root / "long.txt").write_bytes(original.encode("utf-8"))

    async def check():
        async with mcp.active() as (client, _):
            pointer = (await mcp.call(client, "read_file", path="long.txt"))["result_id"]
            section = 0
            remaining = original
            for _ in range(100):
                reply = await client.call_tool_mcp("read_more", {"result_id": pointer, "section": section})
                page = page_before_next(reply, remaining)
                remaining = remaining[len(page["quoted_data"]) :]
                if not remaining:
                    assert page.get("next_section") is None
                    assert section > 0
                    break
                next_section = page["next_section"]
                assert next_section > section
                section = next_section
            else:
                pytest.fail("pagination did not finish")

    run(check())


@pytest.mark.parametrize("variant", ["blocks", "image", "structured", "metadata", "error"])
def test_http_tool_result_fence(run, mcp, monkeypatch, variant):
    canary = "unfiltered-result-" + uuid4().hex
    small = TextContent(type="text", text=canary)
    payload = canary * 150
    incoming = {
        "blocks": ToolResult(content=[small] * 100),
        "image": ToolResult(
            content=[
                ImageContent(
                    mime_type="image/png",
                    data="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aD1sAAAAASUVORK5CYII=",
                )
            ]
            * 60
        ),
        "structured": ToolResult(content=[small], structured_content={"data": payload}),
        "metadata": ToolResult(content=[small], meta={"data": payload}),
        "error": ToolResult(content=[small] * 100, is_error=True),
    }[variant]
    original = FunctionTool.run
    called = []

    async def handler(self, arguments):
        if self.name == "list_dir":
            called.append(self.name)
            return incoming
        return await original(self, arguments)

    async def check():
        token = mcp.sign(mcp.claims(await mcp.new_run()))
        async with mcp.server(start_lifespan=True) as app, mcp.http_client(app, token) as client:
            control = await mcp.call(client, "list_dir", path=".")
            assert control["result_id"]
            monkeypatch.setattr(FunctionTool, "run", handler)

            async def wire_result():
                response = await mcp.raw(app, token, "tools/call", {"name": "list_dir", "arguments": {"path": "."}})
                assert response.status_code == 200
                return response.json()["result"]

            wire = await wire_result()
            assert called == ["list_dir"]
            assert len(json.dumps(wire, ensure_ascii=False, separators=(",", ":"))) <= 4000
            assert "structuredContent" not in wire and "_meta" not in wire
            (block,) = wire["content"]
            assert block["type"] == "text"
            assert wire.get("isError", False) == (variant == "error")
            if not wire.get("isError"):
                pointer = json.loads(block["text"])["result_id"]
                assert pointer
                assert (await mcp.call(client, "read_more", result_id=pointer))["quoted_data"]
            else:
                assert payload not in str(wire)

            def crash(*args, **kwargs):
                raise ValueError(canary)

            monkeypatch.setattr(results, "check_result", crash)
            refused = await wire_result()
            assert called == ["list_dir", "list_dir"]
            assert refused.pop("resultType", "complete") == "complete"
            assert refused == {"content": [{"type": "text", "text": "Tool result unavailable."}], "isError": True}

    run(check())


def test_continuation_capacity_per_run(run, mcp):
    """backend.app.mcp.limits.MAX_CONTINUATIONS_PER_RUN = 100. Evict in insertion order, even after reads."""

    async def check():
        file = mcp.root / "item.txt"
        owner = await mcp.new_run()
        other = await mcp.new_run()
        async with (
            mcp.server(start_lifespan=True) as app,
            mcp.http_client(app, mcp.sign(mcp.claims(owner))) as client,
            mcp.http_client(app, mcp.sign(mcp.claims(other))) as neighbor,
        ):

            async def save(c, value):
                file.write_text(value, encoding="utf-8")
                reply = await mcp.call(c, "read_file", path=file.name)
                return reply["result_id"]

            outside = await save(neighbor, "neighbor")
            pointers = [await save(client, f"private-{i}") for i in range(100)]
            assert len(set(pointers)) == 100
            for i, pointer in enumerate(pointers):
                assert await mcp.pages(client, pointer) == [f"private-{i}"]
            assert await mcp.pages(client, pointers[0]) == ["private-0"]
            newest = await save(client, "newest")
            denial = await client.call_tool_mcp("read_more", {"result_id": pointers[0]})
            assert denial.is_error and "private-0" not in serialized(denial)
            assert await mcp.pages(client, pointers[1]) == ["private-1"]
            assert await mcp.pages(client, newest) == ["newest"]
            assert await mcp.pages(neighbor, outside) == ["neighbor"]

    run(check())


def test_small_file_summary_and_quoted_continuation(run, mcp):
    name = "short.txt"
    canary = "short-private-" + uuid4().hex
    (mcp.root / name).write_bytes(canary.encode())

    async def check():
        async with mcp.active() as (client, _):
            reply = await mcp.call(client, "read_file", path=name)
            assert reply["path"] == name and reply["size_bytes"] == len(canary.encode())
            assert canary not in json.dumps(reply)
            page = await mcp.call(client, "read_more", result_id=reply["result_id"])
            assert page.pop("quoted_data") == canary
            assert canary not in json.dumps(page)

    run(check())
