"""PR (d) d2, MVP item 7: `PgRunStore` against real Postgres (`-m integration`), checked against `MemoryRunStore`.

Runs inside the `api` container (d5), against a throwaway database named in `ARGUS_TEST_DATABASE_URL` (asyncpg
URL, the name ends in `_test`).
Contract: `backend.app.runs.pg_store.PgRunStore(url)` has the `MemoryRunStore` methods (`add_run`, `update_run`,
`add_step`, `add_checkpoint`, `get_run_access`) plus `close()`; migration 0002 adds nullable `role` and `deadline`
to `run`; a run without both gives no access (`None`), in both stores.
"""

import asyncio
import datetime as dt
import os

import pytest
import sqlalchemy as sa

pytestmark = pytest.mark.integration

MARK = "pr-d d2 check"
T0 = dt.datetime(2026, 1, 15, 12, 0, tzinfo=dt.UTC)


@pytest.fixture
def db_url() -> str:
    url = os.environ.get("ARGUS_TEST_DATABASE_URL", "")
    assert url, "set ARGUS_TEST_DATABASE_URL to a throwaway database"
    name = url.rsplit("/", 1)[-1].split("?")[0]  # only the name reaches a failure message, never the password
    assert name.endswith("_test"), "the test database name must end in _test"
    return url


@pytest.fixture
def pg(db_url):
    """A migrated database with no rows left from an earlier run of these checks."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    from backend.app.db.migrate import upgrade

    upgrade(db_url)
    upgrade(db_url)  # a second upgrade is a no-op

    async def clear():
        engine = create_async_engine(db_url, poolclass=NullPool)
        async with engine.begin() as conn:
            await conn.execute(sa.text("DELETE FROM run WHERE task = :t"), {"t": MARK})
        await engine.dispose()

    asyncio.run(clear())
    yield db_url
    asyncio.run(clear())


def _norm(rows: list[dict]) -> list[dict]:
    """Run folders keep step and checkpoint times as ISO text; Postgres returns datetimes."""
    return [
        {**row, "at": dt.datetime.fromisoformat(row["at"]) if isinstance(row["at"], str) else row["at"]} for row in rows
    ]


async def _pg_rows(url: str, run_id: str) -> dict:
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    from backend.app.db.tables import checkpoint, run, run_step

    engine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.connect() as conn:

            async def rows(stmt):
                return [dict(r) for r in (await conn.execute(stmt)).mappings()]

            return {
                "run": await rows(
                    sa.select(*[c for c in run.columns if c.name not in ("role", "deadline")]).where(run.c.id == run_id)
                ),
                "run_step": await rows(
                    sa.select(*[c for c in run_step.columns if c.name != "id"])
                    .where(run_step.c.run == run_id)
                    .order_by(run_step.c.id)
                ),
                "checkpoint": await rows(
                    sa.select(*[c for c in checkpoint.columns if c.name != "id"])
                    .where(checkpoint.c.run == run_id)
                    .order_by(checkpoint.c.id)
                ),
            }
    finally:
        await engine.dispose()


async def _folder_flow(store, root):
    from backend.app.runs.folders import RunFolders

    now = {"t": T0}
    folders = RunFolders(root, store, lambda: now["t"])
    r = await folders.create(task=MARK, slug="pgcheck", orchestrator="claude")
    await r.add_step("plan", "claude", "read_file", "ok", 0.25)
    now["t"] += dt.timedelta(minutes=1)
    await r.checkpoint("plan", {"files": ["a.py"], "n": 1})
    await r.add_step("build", "codex", "write_file", "ok", 1.5)
    await r.checkpoint("build", {"done": True})
    now["t"] += dt.timedelta(minutes=2)
    await r.finish("done")
    return r.id


def test_run_folder_rows_match_the_memory_store(pg, tmp_path):
    from backend.app.runs.pg_store import PgRunStore
    from backend.app.runs.store import MemoryRunStore

    async def flow():
        memory = MemoryRunStore()
        mem_id = await _folder_flow(memory, tmp_path / "mem")
        store = PgRunStore(pg)
        try:
            pg_id = await _folder_flow(store, tmp_path / "pg")
        finally:
            await store.close()
        assert pg_id == mem_id
        got = await _pg_rows(pg, pg_id)
        want = memory.snapshot()
        assert got["run"] == want["run"]
        assert _norm(got["run_step"]) == _norm(want["run_step"])
        assert _norm(got["checkpoint"]) == _norm(want["checkpoint"])
        assert got["run"][0]["status"] == "done" and got["run"][0]["ended"] == T0 + dt.timedelta(minutes=3)

    asyncio.run(flow())


def test_run_access_matches_the_memory_store(pg):
    from backend.app.runs.pg_store import PgRunStore
    from backend.app.runs.store import MemoryRunStore, RunAccess

    base = {"task": MARK, "orchestrator": "claude", "status": "running", "started": T0, "ended": None}
    deadline = T0 + dt.timedelta(hours=1)

    async def flow():
        memory = MemoryRunStore()
        store = PgRunStore(pg)
        try:
            for s in (memory, store):
                await s.add_run({"id": "2026-01-15T1200_no-access", **base})
                await s.add_run({"id": "2026-01-15T1200_coder", **base, "role": "coder", "deadline": deadline})
            for s in (memory, store):
                assert await s.get_run_access("2026-01-15T1200_no-access") is None
                assert await s.get_run_access("2026-01-15T1200_missing") is None
                got = await s.get_run_access("2026-01-15T1200_coder")
                assert got == RunAccess("coder", "running", None, deadline)
                assert got.deadline.utcoffset() is not None
            for s in (memory, store):
                await s.update_run("2026-01-15T1200_coder", status="done", ended=T0 + dt.timedelta(minutes=5))
            want = await memory.get_run_access("2026-01-15T1200_coder")
            assert await store.get_run_access("2026-01-15T1200_coder") == want
            assert want == RunAccess("coder", "done", T0 + dt.timedelta(minutes=5), deadline)
        finally:
            await store.close()

    asyncio.run(flow())


def test_deleting_a_run_deletes_its_steps_and_checkpoints(pg, tmp_path):
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.pool import NullPool

    from backend.app.runs.pg_store import PgRunStore

    async def flow():
        store = PgRunStore(pg)
        try:
            run_id = await _folder_flow(store, tmp_path)
        finally:
            await store.close()
        engine = create_async_engine(pg, poolclass=NullPool)
        async with engine.begin() as conn:
            await conn.execute(sa.text("DELETE FROM run WHERE id = :i"), {"i": run_id})
        await engine.dispose()
        assert await _pg_rows(pg, run_id) == {"run": [], "run_step": [], "checkpoint": []}

    asyncio.run(flow())
