"""PR (d) d3, MVP item 7: the two-task repo lock check against real Redis (`-m integration`).

Runs inside the `api` container (d5) against `ARGUS_TEST_REDIS_URL`, which must name database 15
(e.g. `redis://:<password>@redis:6379/15`), so it never touches the app's queue (database 0). It never flushes;
it deletes only its own queue key. It uses its own arq queue name
and a repo folder in a temporary projects root, so its lock keys are its own.
"""

import asyncio
import os

import pytest
from arq.connections import RedisSettings, create_pool
from arq.worker import Worker, func

from backend.app.safety.repo_lock import RepoLock, run_locked

pytestmark = pytest.mark.integration

QUEUE = "argus-test:queue"


@pytest.fixture
def redis_url() -> str:
    url = os.environ.get("ARGUS_TEST_REDIS_URL", "")
    assert url, "set ARGUS_TEST_REDIS_URL to a throwaway Redis database"
    db = url.rsplit("/", 1)[-1].split("?")[0]
    assert db == "15", "the test Redis database must be 15"
    return url


def test_two_tasks_on_one_repo_on_real_redis(projects, redis_url):
    async def flow():
        redis = await create_pool(RedisSettings.from_dsn(redis_url), default_queue_name=QUEUE)
        await redis.delete(QUEUE)
        lock = RepoLock(redis, projects_root=projects)
        log = []

        async def job(ctx, repo, label, ticket=None):
            log.append(("try", label, ctx["job_try"]))

            async def work():
                log.append(("start", label))
                await asyncio.sleep(0.3 if label == "A" else 0.05)
                log.append(("end", label))

            return await run_locked(ctx, lock, "job", repo, work, label, ticket=ticket, retry_delay=0.05)

        repo = str(projects / "alpha")
        await redis.enqueue_job("job", repo, "A", _queue_name=QUEUE)
        await redis.enqueue_job("job", repo, "B", _queue_name=QUEUE, _defer_by=0.1)
        worker = Worker(
            functions=[func(job, name="job")],
            redis_pool=redis,
            queue_name=QUEUE,
            burst=True,
            poll_delay=0.02,
            handle_signals=False,
        )
        await asyncio.wait_for(worker.main(), 20)
        await redis.aclose()
        assert [e for e in log if e[0] in ("start", "end")] == [
            ("start", "A"),
            ("end", "A"),
            ("start", "B"),
            ("end", "B"),
        ]
        assert [e[2] for e in log if e[0] == "try"].count(1) == len([e for e in log if e[0] == "try"])
        assert worker.jobs_failed == 0 and worker.jobs_retried == 0

    asyncio.run(flow())
