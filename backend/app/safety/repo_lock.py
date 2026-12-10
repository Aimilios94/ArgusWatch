"""Per-repo lock (MVP item 7): one task per repo at a time, first in first out.

- The key is the repo's resolved path under the projects root (`/projects` in the containers), hashed.
- The lock is a Redis key holding the owner's random token, with a time limit (`lock_ttl`). The owner renews it
  while its task runs, so a crashed worker's lock simply expires. Only the token's owner can renew or release it.
- Waiting tasks hold a ticket in the repo's queue (a sorted set by arrival number). Only the ticket at the head
  may take a free lock, so tasks start in the order they arrived. A ticket stays alive only while its task keeps
  asking (`ticket_ttl`); a dead ticket at the head is dropped, so a lost task can't block the repo.
- A task that can't get the lock never waits inside its job: `run_locked` enqueues a fresh deferred arq job that
  carries the same ticket and returns. A fresh job starts at try 1 with a fresh job timeout, so waiting uses up
  neither arq's retries nor its job timeout.

Every check-and-change runs as one Lua script, so two workers can't both take the lock.
"""

import asyncio
import hashlib
import secrets
from collections.abc import Awaitable, Callable
from contextlib import suppress
from pathlib import Path
from typing import Any

PROJECTS_ROOT = Path("/projects")
PREFIX = "argus:repo-lock"
REQUEUED = "requeued"

# KEYS: lock, queue (zset ticket -> arrival number), alive (hash ticket -> expiry ms), arrival counter.
# ARGV: ticket, new owner token, lock ttl ms, ticket ttl ms. Returns 1 when the lock was taken.
_ACQUIRE = """
local t = redis.call('TIME')
local now = tonumber(t[1]) * 1000 + math.floor(tonumber(t[2]) / 1000)
if not redis.call('ZSCORE', KEYS[2], ARGV[1]) then
  redis.call('ZADD', KEYS[2], redis.call('INCR', KEYS[4]), ARGV[1])
end
redis.call('HSET', KEYS[3], ARGV[1], now + tonumber(ARGV[4]))
while true do
  local head = redis.call('ZRANGE', KEYS[2], 0, 0)[1]
  if not head then break end
  local expires = tonumber(redis.call('HGET', KEYS[3], head))
  if expires and expires > now then break end
  redis.call('ZREM', KEYS[2], head)
  redis.call('HDEL', KEYS[3], head)
end
if redis.call('ZRANGE', KEYS[2], 0, 0)[1] ~= ARGV[1] or redis.call('EXISTS', KEYS[1]) == 1 then
  return 0
end
redis.call('SET', KEYS[1], ARGV[2], 'PX', ARGV[3])
redis.call('ZREM', KEYS[2], ARGV[1])
redis.call('HDEL', KEYS[3], ARGV[1])
return 1
"""
_RENEW = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('PEXPIRE', KEYS[1], ARGV[2])
end
return 0
"""
_RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""


class LockLost(Exception):
    """The lock expired or was taken while the task ran; the task was stopped."""


def repo_key(repo: str | Path, projects_root: Path = PROJECTS_ROOT) -> str:
    """The lock id of a repo folder: its resolved path, which must be a folder strictly under the projects root."""
    try:
        root = Path(projects_root).resolve(strict=True)
        resolved = Path(repo).resolve(strict=True)
    except OSError:
        raise ValueError("A repo must be a folder under the projects root.") from None
    if resolved == root or not resolved.is_relative_to(root) or not resolved.is_dir():
        raise ValueError("A repo must be a folder under the projects root.")
    return hashlib.sha256(resolved.as_posix().encode()).hexdigest()


class RepoLock:
    def __init__(
        self,
        redis,
        *,
        projects_root: Path = PROJECTS_ROOT,
        lock_ttl: float = 60.0,
        ticket_ttl: float = 120.0,
    ) -> None:
        self.redis = redis
        self.projects_root = Path(projects_root)
        self.lock_ttl = lock_ttl
        self.ticket_ttl = ticket_ttl
        self._acquire = redis.register_script(_ACQUIRE)
        self._renew = redis.register_script(_RENEW)
        self._release = redis.register_script(_RELEASE)

    def _keys(self, repo: str | Path) -> tuple[str, str, str, str]:
        key = repo_key(repo, self.projects_root)
        return f"{PREFIX}:{key}", f"{PREFIX}:{key}:queue", f"{PREFIX}:{key}:alive", f"{PREFIX}:seq"

    @staticmethod
    def _ms(seconds: float) -> int:
        return max(1, int(seconds * 1000))

    async def try_acquire(self, repo: str | Path, ticket: str) -> str | None:
        """Join the repo's queue (once per ticket) and take the lock if this ticket is first and it is free."""
        token = secrets.token_hex(16)
        args = [ticket, token, self._ms(self.lock_ttl), self._ms(self.ticket_ttl)]
        taken = await self._acquire(keys=list(self._keys(repo)), args=args)
        return token if int(taken) == 1 else None

    async def renew(self, repo: str | Path, token: str) -> bool:
        return int(await self._renew(keys=[self._keys(repo)[0]], args=[token, self._ms(self.lock_ttl)])) == 1

    async def release(self, repo: str | Path, token: str) -> bool:
        return int(await self._release(keys=[self._keys(repo)[0]], args=[token])) == 1


async def hold(lock: RepoLock, repo: str | Path, token: str, work: Callable[[], Awaitable[Any]]) -> Any:
    """Run `work` while renewing the lock every third of its time limit; stop it with `LockLost` if renewal fails."""
    task = asyncio.ensure_future(work())
    lost = False

    async def keep() -> None:
        nonlocal lost
        while True:
            await asyncio.sleep(lock.lock_ttl / 3)
            try:
                renewed = await lock.renew(repo, token)
            except Exception:  # noqa: BLE001 - an unreachable Redis means the lock can't be kept
                renewed = False
            if not renewed:
                lost = True
                task.cancel()
                return

    keeper = asyncio.create_task(keep())
    try:
        result = await task
    except asyncio.CancelledError:
        if lost:
            raise LockLost(f"repo lock lost: {repo}") from None
        raise
    finally:
        keeper.cancel()
        with suppress(asyncio.CancelledError):
            await keeper
    if lost:  # the work swallowed the cancel and returned: its result came without the lock
        raise LockLost(f"repo lock lost: {repo}")
    return result


async def run_locked(
    ctx: dict,
    lock: RepoLock,
    function: str,
    repo: str,
    work: Callable[[], Awaitable[Any]],
    *args: Any,
    ticket: str | None = None,
    retry_delay: float = 5.0,
) -> Any:
    """The body of an arq job `function(ctx, repo, *args, ticket=None)` that must run alone on its repo.

    Without the lock: enqueue a fresh deferred `function(repo, *args, ticket=ticket)` and return `REQUEUED`.
    With it: run `work()` while renewing the lock, then release it (also on failure or cancellation).
    """
    if retry_delay >= lock.ticket_ttl:
        raise ValueError("retry_delay must be shorter than the ticket's time limit, or the task loses its place.")
    ticket = ticket or secrets.token_hex(16)
    token = await lock.try_acquire(repo, ticket)
    if token is None:
        await ctx["redis"].enqueue_job(function, repo, *args, ticket=ticket, _defer_by=retry_delay)
        return REQUEUED
    try:
        return await hold(lock, repo, token, work)
    finally:
        with suppress(Exception):
            await lock.release(repo, token)
