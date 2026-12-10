"""The Postgres run store (PR (d), MVP item 7): the same methods as `MemoryRunStore`, on `run`, `run_step` and
`checkpoint` (migrations 0001 and 0002). The `api` uses it; `MemoryRunStore` stays for tests.

Each method runs in its own transaction. Rows may only hold the tables' columns: an unknown field is refused
before anything is written, so a typo can't be dropped silently.
"""

import datetime as dt
from typing import Any

import sqlalchemy as sa
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.tables import checkpoint, run, run_step

from .store import RunAccess

_RUN_FIELDS = frozenset(c.name for c in run.columns)
_STEP_FIELDS = frozenset(c.name for c in run_step.columns) - {"id"}
_CHECKPOINT_FIELDS = frozenset(c.name for c in checkpoint.columns) - {"id"}


def _checked(row: dict, allowed: frozenset[str], table: str) -> dict:
    unknown = set(row) - allowed
    if unknown:
        raise ValueError(f"{table}: unknown fields {sorted(unknown)}")
    return dict(row)


def _when(value: Any) -> Any:
    # Run folders pass step and checkpoint times as ISO strings; the columns are timestamptz.
    return dt.datetime.fromisoformat(value) if isinstance(value, str) else value


class PgRunStore:
    def __init__(self, url: str | URL) -> None:
        # NullPool, as in PgAuthStore: the PC commands and checks each run their own event loop.
        self._engine = create_async_engine(url, poolclass=NullPool)

    async def close(self) -> None:
        await self._engine.dispose()

    async def _run(self, stmt) -> None:
        async with self._engine.begin() as conn:
            await conn.execute(stmt)

    async def add_run(self, row: dict) -> None:
        values = _checked(row, _RUN_FIELDS, "run")
        await self._run(sa.insert(run).values(**values))

    async def update_run(self, run_id: str, **fields: Any) -> None:
        values = _checked(fields, _RUN_FIELDS - {"id"}, "run")
        if values:
            await self._run(sa.update(run).where(run.c.id == run_id).values(**values))

    async def get_run_access(self, run_id: str) -> RunAccess | None:
        stmt = sa.select(run.c.role, run.c.status, run.c.ended, run.c.deadline).where(run.c.id == run_id)
        async with self._engine.connect() as conn:
            row = (await conn.execute(stmt)).mappings().first()
        if row is None or row["role"] is None or row["deadline"] is None:
            return None
        return RunAccess(row["role"], row["status"], row["ended"], row["deadline"])

    async def add_step(self, row: dict) -> None:
        values = _checked(row, _STEP_FIELDS, "run_step")
        values["at"] = _when(values.get("at"))
        await self._run(sa.insert(run_step).values(**values))

    async def add_checkpoint(self, row: dict) -> None:
        values = _checked(row, _CHECKPOINT_FIELDS, "checkpoint")
        values["at"] = _when(values.get("at"))
        await self._run(sa.insert(checkpoint).values(**values))
