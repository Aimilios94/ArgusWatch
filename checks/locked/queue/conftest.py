"""Shared fixtures for the per-repo lock checks (PR (d) d3, MVP item 7; docs/plans/week2-fences.md item 7).

The contract these checks pin (backend/app/safety/repo_lock.py):
- `repo_key(repo, projects_root)`: the lock id of a folder strictly under the projects root (resolved, so two
  spellings of one folder share a lock); anything else raises `ValueError`.
- `RepoLock(redis, projects_root=, lock_ttl=, ticket_ttl=)`: `await try_acquire(repo, ticket)` -> owner token or
  `None`; `await renew(repo, token)` / `await release(repo, token)` -> bool, only for the owner's token.
  A ticket joins the repo's queue on its first try; only the first live ticket gets a free lock.
- `run_locked(ctx, lock, function, repo, work, *args, ticket=None, retry_delay=)`: the body of an arq job; without
  the lock it enqueues a fresh deferred `function(repo, *args, ticket=...)` and returns `REQUEUED`; with it, it
  runs `work()` while renewing the lock and releases it after. A lost lock stops the work with `LockLost`.

Redis here is fakeredis (with Lua), wrapped as arq's `ArqRedis`, so a real arq `Worker` runs the jobs.
"""

import asyncio

import fakeredis
import pytest
from arq.connections import ArqRedis
from fakeredis.aioredis import FakeAsyncRedisConnection
from redis.asyncio import ConnectionPool


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture
def run():
    return _run


@pytest.fixture
def projects(tmp_path):
    """A projects root with two repo folders, `alpha` and `beta`, each with an AGENTS.md."""
    root = tmp_path / "projects"
    for name in ("alpha", "beta"):
        (root / name).mkdir(parents=True)
        (root / name / "AGENTS.md").write_text("# rules\n", encoding="utf-8", newline="\n")
    return root


@pytest.fixture(autouse=True)
def _no_redis_info_log(monkeypatch):
    """arq logs `INFO server` when a worker starts; fakeredis has no INFO command, and the log checks nothing."""

    async def _skip(*_args):
        return None

    monkeypatch.setattr("arq.worker.log_redis_info", _skip)


@pytest.fixture
def make_redis():
    """`make_redis()` -> a fresh `ArqRedis` on one in-memory server per test (call it inside the event loop)."""
    server = fakeredis.FakeServer()

    def _make() -> ArqRedis:
        return ArqRedis(connection_pool=ConnectionPool(connection_class=FakeAsyncRedisConnection, server=server))

    return _make
