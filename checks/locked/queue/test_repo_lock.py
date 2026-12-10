"""PR (d) d3, MVP item 7: one task per repo, first in first out, with a Redis lock that only its owner releases.

Plan rows (docs/plans/week2-fences.md, "queue"): two tasks on one repo: the second waits and starts after the
first; two repos run together; only the owner releases; a crashed holder's lock expires; a running holder's lock
is renewed past its time limit; FIFO order; with a short job timeout, waiting uses up neither retries nor the
timeout. Plus: a lost lock stops the work; a failed task still releases; a dead ticket can't block the repo.
"""

import asyncio

import pytest
from arq.worker import Worker, func

from backend.app.safety.repo_lock import PREFIX, REQUEUED, LockLost, RepoLock, hold, repo_key, run_locked


async def _work(seconds: float, log: list, label: str):
    log.append(("start", label))
    await asyncio.sleep(seconds)
    log.append(("end", label))
    return label


def _job(lock: RepoLock, log: list, seconds: dict, retry_delay: float = 0.05, name: str = "job"):
    async def job(ctx, repo, label, ticket=None):
        log.append(("try", label, ctx["job_try"]))

        async def work():
            return await _work(seconds[label], log, label)

        return await run_locked(ctx, lock, name, repo, work, label, ticket=ticket, retry_delay=retry_delay)

    return func(job, name=name)


async def _drain(redis, function, **settings) -> Worker:
    worker = Worker(
        functions=[function], redis_pool=redis, burst=True, poll_delay=0.02, handle_signals=False, **settings
    )
    # Not worker.close(): it signals SIGUSR1, which Windows lacks. Burst mode has already finished every job.
    await asyncio.wait_for(worker.main(), 20)
    return worker


def _events(log, kind):
    return [e[1] for e in log if e[0] == kind]


# --- repo keys ---


def test_repo_key_is_the_resolved_folder(projects):
    assert repo_key(projects / "alpha", projects) == repo_key(projects / "beta" / ".." / "alpha", projects)
    assert repo_key(projects / "alpha", projects) != repo_key(projects / "beta", projects)


@pytest.mark.parametrize("where", ["root", "outside", "missing", "file"])
def test_repo_key_refuses_anything_but_a_folder_under_the_root(projects, tmp_path, where):
    (tmp_path / "elsewhere").mkdir()
    target = {
        "root": projects,
        "outside": tmp_path / "elsewhere",
        "missing": projects / "nope",
        "file": projects / "alpha" / "AGENTS.md",
    }[where]
    with pytest.raises(ValueError):
        repo_key(target, projects)


# --- the lock itself ---


def test_only_the_owner_renews_or_releases(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects)
        repo = projects / "alpha"
        token = await lock.try_acquire(repo, "t1")
        assert token
        assert await lock.release(repo, "not-the-token") is False
        assert await lock.renew(repo, "not-the-token") is False
        assert await lock.try_acquire(repo, "t2") is None
        assert await lock.release(repo, token) is True
        assert await lock.try_acquire(repo, "t2")

    run(flow())


def test_two_repos_lock_independently(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects)
        assert await lock.try_acquire(projects / "alpha", "a")
        assert await lock.try_acquire(projects / "beta", "b")

    run(flow())


def test_fifo_order_among_waiting_tickets(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects)
        repo = projects / "alpha"
        holder = await lock.try_acquire(repo, "holder")
        for ticket in ("t1", "t2", "t3"):
            assert await lock.try_acquire(repo, ticket) is None
        await lock.release(repo, holder)
        assert await lock.try_acquire(repo, "t3") is None
        assert await lock.try_acquire(repo, "t2") is None
        first = await lock.try_acquire(repo, "t1")
        assert first
        await lock.release(repo, first)
        assert await lock.try_acquire(repo, "t3") is None
        second = await lock.try_acquire(repo, "t2")
        assert second
        await lock.release(repo, second)
        assert await lock.try_acquire(repo, "t3")

    run(flow())


def test_a_crashed_holders_lock_expires(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, lock_ttl=0.2)
        repo = projects / "alpha"
        assert await lock.try_acquire(repo, "crashed")  # never renewed, never released
        assert await lock.try_acquire(repo, "next") is None
        await asyncio.sleep(0.35)
        assert await lock.try_acquire(repo, "next")

    run(flow())


def test_a_dead_ticket_cannot_block_the_repo(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, ticket_ttl=0.2)
        repo = projects / "alpha"
        holder = await lock.try_acquire(repo, "holder")
        assert await lock.try_acquire(repo, "gone") is None  # joins the queue, then never asks again
        await lock.release(repo, holder)
        assert await lock.try_acquire(repo, "later") is None  # "gone" is still first and alive
        await asyncio.sleep(0.35)
        assert await lock.try_acquire(repo, "later")

    run(flow())


def test_a_running_holders_lock_is_renewed_past_its_time_limit(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, lock_ttl=0.3)
        repo = projects / "alpha"
        token = await lock.try_acquire(repo, "runner")
        log = []
        task = asyncio.create_task(hold(lock, repo, token, lambda: _work(1.0, log, "long")))
        for _ in range(3):
            await asyncio.sleep(0.3)
            assert await lock.try_acquire(repo, "other") is None
        assert await task == "long"
        assert await lock.release(repo, token) is True  # still the owner after 3x its time limit

    run(flow())


@pytest.mark.parametrize("failure", ["refused", "redis down"])
def test_a_lost_lock_stops_the_work(projects, make_redis, run, failure):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, lock_ttl=0.15)
        repo = projects / "alpha"
        token = await lock.try_acquire(repo, "runner")

        async def renew(*_):
            if failure == "redis down":
                raise ConnectionError("redis down")
            return False

        lock.renew = renew
        log = []
        with pytest.raises(LockLost):
            await hold(lock, repo, token, lambda: _work(2.0, log, "long"))
        assert log == [("start", "long")]

    run(flow())


def test_work_that_swallows_the_stop_still_raises_lock_lost(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, lock_ttl=0.15)
        repo = projects / "alpha"
        token = await lock.try_acquire(repo, "runner")

        async def refused(*_):
            return False

        lock.renew = refused

        async def stubborn():
            try:
                await asyncio.sleep(2.0)
            except asyncio.CancelledError:
                return "finished anyway"
            return "never"

        with pytest.raises(LockLost):
            await hold(lock, repo, token, stubborn)

    run(flow())


def test_nothing_is_left_behind_once_every_ticket_is_served(projects, make_redis, run):
    """Served tickets leave the queue and their expiry entry; dead ones too. Only the arrival counter stays."""

    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects, ticket_ttl=0.2)
        repo = projects / "alpha"
        holder = await lock.try_acquire(repo, "holder")
        assert await lock.try_acquire(repo, "dead") is None  # joins, then never asks again
        assert await lock.try_acquire(repo, "served") is None
        await lock.release(repo, holder)
        await asyncio.sleep(0.3)
        token = await lock.try_acquire(repo, "served")  # drops "dead", takes the lock
        assert token
        await lock.release(repo, token)
        assert sorted(await redis.keys(f"{PREFIX}:*")) == [f"{PREFIX}:seq".encode()]

    run(flow())


def test_a_served_ticket_joins_at_the_back_when_it_asks_again(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects)
        repo = projects / "alpha"
        first = await lock.try_acquire(repo, "t1")
        assert await lock.try_acquire(repo, "t2") is None
        await lock.release(repo, first)
        assert await lock.try_acquire(repo, "t1") is None  # t2 has waited longer
        assert await lock.try_acquire(repo, "t2")

    run(flow())


def test_a_time_limit_under_a_millisecond_still_works(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, lock_ttl=0.0004, ticket_ttl=0.0004)
        assert await lock.try_acquire(projects / "alpha", "t1")

    run(flow())


# --- arq jobs ---


def test_second_task_on_one_repo_waits_and_starts_after_the_first(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects)
        log = []
        job = _job(lock, log, {"A": 0.3, "B": 0.05})
        repo = str(projects / "alpha")
        await redis.enqueue_job("job", repo, "A")
        await redis.enqueue_job("job", repo, "B", _defer_by=0.1)
        worker = await _drain(redis, job)
        runs = [e for e in log if e[0] in ("start", "end")]
        assert runs == [("start", "A"), ("end", "A"), ("start", "B"), ("end", "B")]
        assert _events(log, "try").count("B") >= 2  # B was re-queued at least once
        assert worker.jobs_failed == 0 and worker.jobs_retried == 0

    run(flow())


def test_two_repos_run_together(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects)
        started = {"alpha": asyncio.Event(), "beta": asyncio.Event()}

        async def job(ctx, repo, label, ticket=None):
            async def work():
                started[label].set()
                other = "beta" if label == "alpha" else "alpha"
                await asyncio.wait_for(started[other].wait(), 5)  # times out if the repos ran one by one
                return label

            return await run_locked(ctx, lock, "job", repo, work, label, ticket=ticket, retry_delay=0.05)

        await redis.enqueue_job("job", str(projects / "alpha"), "alpha")
        await redis.enqueue_job("job", str(projects / "beta"), "beta")
        worker = await _drain(redis, func(job, name="job"))
        assert worker.jobs_complete == 2 and worker.jobs_failed == 0

    run(flow())


def test_fifo_order_through_the_queue(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects)
        log = []
        job = _job(lock, log, {"A": 0.3, "B": 0.05, "C": 0.05, "D": 0.05}, retry_delay=0.03)
        repo = str(projects / "alpha")
        await redis.enqueue_job("job", repo, "A")
        for i, label in enumerate("BCD", start=1):
            await redis.enqueue_job("job", repo, label, _defer_by=0.05 * i)
        await _drain(redis, job)
        assert _events(log, "start") == ["A", "B", "C", "D"]

    run(flow())


def test_waiting_uses_neither_retries_nor_the_job_timeout(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects)
        repo = str(projects / "alpha")
        outside = await lock.try_acquire(repo, "outside")  # held for 2.5 s, longer than the 1 s job timeout

        async def let_go():
            await asyncio.sleep(2.5)
            await lock.release(repo, outside)

        log = []
        job = _job(lock, log, {"B": 0.05}, retry_delay=0.2)
        await redis.enqueue_job("job", repo, "B")
        releaser = asyncio.create_task(let_go())
        worker = await _drain(redis, job, job_timeout=1, max_tries=1)
        await releaser
        tries = [e for e in log if e[0] == "try"]
        assert len(tries) >= 5 and all(e[2] == 1 for e in tries)  # every wait was a fresh job at try 1
        assert _events(log, "end") == ["B"]
        assert worker.jobs_failed == 0 and worker.jobs_retried == 0

    run(flow())


def test_a_failed_task_still_releases_the_lock(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects)
        repo = projects / "alpha"

        async def boom():
            raise RuntimeError("task failed")

        with pytest.raises(RuntimeError):
            await run_locked({"redis": redis}, lock, "job", str(repo), boom)
        assert await lock.try_acquire(repo, "next")

    run(flow())


def test_requeue_carries_the_ticket_and_args(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        lock = RepoLock(redis, projects_root=projects)
        repo = str(projects / "alpha")
        assert await lock.try_acquire(repo, "holder")
        sent = []

        class Recorder:
            async def enqueue_job(self, function, *args, **kwargs):
                sent.append((function, args, kwargs))

        result = await run_locked({"redis": Recorder()}, lock, "job", repo, None, "x", 2, ticket="mine", retry_delay=3)
        assert result == REQUEUED == "requeued"
        assert sent == [("job", (repo, "x", 2), {"ticket": "mine", "_defer_by": 3})]

    run(flow())


def test_a_retry_delay_longer_than_the_ticket_life_is_refused(projects, make_redis, run):
    async def flow():
        lock = RepoLock(make_redis(), projects_root=projects, ticket_ttl=1)
        with pytest.raises(ValueError):
            await run_locked({}, lock, "job", str(projects / "alpha"), None, retry_delay=1)

    run(flow())
