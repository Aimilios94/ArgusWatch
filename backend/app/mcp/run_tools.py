"""Persist run tools and audit authenticated MCP requests."""

import asyncio
import datetime as dt
import json
from collections.abc import Callable
from uuid import uuid4

from fastmcp.exceptions import ToolError
from fastmcp.server.middleware import Middleware
from fastmcp.tools.base import ToolResult
from mcp import MCPError
from mcp_types import INTERNAL_ERROR, ErrorData

from backend.app.runs import Run, RunFolders

from .auth import RunClaims, verified_claims
from .limits import MAX_ACTION_CHARS, MAX_ACTION_RESULT_CHARS, MAX_NOTE_CHARS, MAX_QUESTION_CHARS
from .results import calling_run, json_result

_METHODS = frozenset(
    {
        "initialize",
        "ping",
        "prompts/get",
        "prompts/list",
        "resources/list",
        "resources/read",
        "resources/templates/list",
        "server/discover",
        "tools/call",
        "tools/list",
    }
)


class RunTools:
    def __init__(self, folders: RunFolders | None, clock: Callable[[], int]):
        self.folders = folders
        self.clock = clock
        self.locks: dict[str, asyncio.Lock] = {}

    async def _open(self, claims: RunClaims) -> Run:
        if self.folders is None:
            raise ToolError("Run storage unavailable.")
        return await self.folders.open(claims.run_id)

    async def _add_state(self, **fields: str) -> str:
        claims = calling_run.get()
        identifier = uuid4().hex
        async with self.locks.setdefault(claims.run_id, asyncio.Lock()):
            run = await self._open(claims)
            at = dt.datetime.fromtimestamp(self.clock(), dt.UTC).isoformat()
            await run.add_state(claims.role, {"id": identifier, **fields, "at": at})
        return identifier

    async def add_step(self, claims: RunClaims, tool: str, **fields: str) -> None:
        async with self.locks.setdefault(claims.run_id, asyncio.Lock()):
            run = await self._open(claims)
            await run.add_step("mcp", claims.role, tool, json.dumps(fields), 0.0)

    async def save_note(self, text: str) -> ToolResult:
        """Save a note under the verified run and role."""
        if len(text) > MAX_NOTE_CHARS:
            raise ToolError("Note exceeds the character limit.")
        return json_result(note_id=await self._add_state(kind="note", text=text))

    async def log_action(self, action: str, result: str) -> ToolResult:
        """Record an action and its result under the verified run and role."""
        if len(action) > MAX_ACTION_CHARS or len(result) > MAX_ACTION_RESULT_CHARS:
            raise ToolError("Action or result exceeds the character limit.")
        identifier = uuid4().hex
        await self.add_step(calling_run.get(), "log_action", id=identifier, action=action, result=result)
        return json_result(action_id=identifier)

    async def ask_human(self, question: str) -> ToolResult:
        """Save a pending question for the human."""
        if len(question) > MAX_QUESTION_CHARS:
            raise ToolError("Question exceeds the character limit.")
        identifier = await self._add_state(kind="question", question=question, status="pending")
        return json_result(question_id=identifier, status="pending")


class RunAuditMiddleware(Middleware):
    def __init__(self, runs: RunTools, names: frozenset[str]):
        self.runs = runs
        self.names = names

    def _operation(self, context) -> str:
        if context.method == "tools/call":
            name = getattr(context.message, "name", None)
            if name in self.names:
                return name
        return context.method if context.method in _METHODS else "mcp"

    async def on_request(self, context, call_next):
        # A verified identity can still be refused by the active-run or role checks.
        claims = verified_claims()
        if claims is None:
            return await call_next(context)

        status = "refused"
        try:
            result = await call_next(context)
            if not isinstance(result, ToolResult) or not result.is_error:
                status = "ok"
            return result
        finally:
            try:
                await self.runs.add_step(claims, self._operation(context), status=status)
            except Exception:  # noqa: BLE001 - storage failures must not reveal details
                raise MCPError(ErrorData(code=INTERNAL_ERROR, message="Run audit unavailable.")) from None
