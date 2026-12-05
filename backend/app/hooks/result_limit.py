"""Measure the compact, alias-serialized MCP result before returning it."""

import json
from collections.abc import Callable

from fastmcp.tools.base import ToolResult
from mcp_types import CallToolResult

RESULT_LIMIT = 4_000


def wire_json(result: ToolResult) -> str:
    envelope = result.to_mcp_result()
    if not isinstance(envelope, CallToolResult):
        envelope = CallToolResult(content=result.content, structured_content=result.structured_content)
    return envelope.model_dump_json(by_alias=True, exclude_none=True)


def unavailable() -> ToolResult:
    return ToolResult(content="Tool result unavailable.", is_error=True)


def check_result(
    result: ToolResult, *, save_overflow: Callable[[ToolResult], str], limit: int = RESULT_LIMIT
) -> ToolResult:
    if len(wire_json(result)) <= limit:
        return result
    if result.is_error:
        return unavailable()
    pointer = ToolResult(content=json.dumps({"result_id": save_overflow(result)}))
    if len(wire_json(pointer)) > limit:
        return unavailable()
    return pointer
