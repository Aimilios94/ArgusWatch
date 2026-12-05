"""Run-owned continuations and the outer tool-result check."""

import json
from collections import OrderedDict
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from secrets import token_urlsafe

from fastmcp.tools.base import ToolResult

from backend.app.hooks.result_limit import RESULT_LIMIT, check_result, unavailable, wire_json

from .auth import RunClaims
from .limits import MAX_CONTINUATIONS_PER_RUN

calling_run: ContextVar[RunClaims] = ContextVar("mcp_calling_run")


def json_result(**fields) -> ToolResult:
    return ToolResult(content=json.dumps(fields, ensure_ascii=False, separators=(",", ":")))


@dataclass(frozen=True)
class Continuation:
    text: str
    role: str
    expires_at: int


class Results:
    def __init__(self, clock: Callable[[], int]):
        self.clock = clock
        self.runs: dict[str, OrderedDict[str, Continuation]] = {}
        self.next_expiry: int | None = None

    def _expire(self):
        now = self.clock()
        if self.next_expiry is None or now < self.next_expiry:
            return
        self.next_expiry = None
        for run_id, entries in list(self.runs.items()):
            for key, entry in list(entries.items()):
                if entry.expires_at <= now:
                    del entries[key]
                else:
                    self._track_expiry(entry.expires_at)
            if not entries:
                del self.runs[run_id]

    def _track_expiry(self, expiry: int):
        if self.next_expiry is None or expiry < self.next_expiry:
            self.next_expiry = expiry

    def save(self, text: str) -> str:
        self._expire()
        run = calling_run.get()
        entries = self.runs.setdefault(run.run_id, OrderedDict())
        key = token_urlsafe(24)
        entries[key] = Continuation(text, run.role, run.expires_at)
        self._track_expiry(run.expires_at)
        if len(entries) > MAX_CONTINUATIONS_PER_RUN:
            entries.popitem(last=False)
        return key

    def checked(self, result: ToolResult) -> ToolResult:
        try:
            return check_result(result, save_overflow=lambda overflow: self.save(wire_json(overflow)))
        except Exception:  # noqa: BLE001 - a failed checker must block the result
            return unavailable()

    async def read_more(self, result_id: str, section: int = 0) -> ToolResult:
        """Read a quoted section of a result owned by this run and role."""
        self._expire()
        run = calling_run.get()
        entry = self.runs.get(run.run_id, {}).get(result_id)
        if entry is None or entry.role != run.role or section < 0 or section > len(entry.text):
            raise ValueError("Continuation unavailable.")

        # A section is a character offset. Measure the actual escaped envelope,
        # halving the slice until it fits, even for heavily escaped text.
        end = min(len(entry.text), section + RESULT_LIMIT)
        while True:
            following = {"next_section": end} if end < len(entry.text) else {}
            page = json_result(quoted_data=entry.text[section:end], result_id=result_id, **following)
            if len(wire_json(page)) <= RESULT_LIMIT:
                return page
            end = section + (end - section) // 2
