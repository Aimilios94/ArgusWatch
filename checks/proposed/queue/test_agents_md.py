"""PR (d) d4, MVP item 7: the queue refuses a task on a repo with no `AGENTS.md` (plan row "queue": no `AGENTS.md`
-> refused).

Contract (backend/app/queue.py): `enqueue_repo_task(redis, function, repo, *args, projects_root=)` enqueues
`function(<resolved repo>, *args)` only for a folder under the projects root with its own `AGENTS.md` (a regular
file in the repo, not a link); otherwise it raises `RepoRefused` (a `ValueError`) and enqueues nothing.
"""

import os

import pytest

from backend.app.queue import RepoRefused, enqueue_repo_task


async def _queued(redis) -> int:
    return await redis.zcard("arq:queue")


def test_a_repo_with_agents_md_is_enqueued(projects, make_redis, run):
    async def flow():
        redis = make_redis()
        job = await enqueue_repo_task(
            redis,
            "job",
            projects / "beta" / ".." / "alpha",
            "x",
            projects_root=projects,
            _job_id="fixed-id",
            ticket="t",
        )
        assert job is not None and job.job_id == "fixed-id"
        info = await job.info()
        assert info.function == "job" and info.args == (str((projects / "alpha").resolve()), "x")
        assert info.kwargs == {"ticket": "t"}
        assert await _queued(redis) == 1

    run(flow())


@pytest.mark.parametrize("case", ["no file", "folder named AGENTS.md", "outside the root", "the root itself"])
def test_a_repo_without_its_own_agents_md_is_refused(projects, tmp_path, make_redis, run, case):
    gamma = projects / "gamma"
    gamma.mkdir()
    if case == "folder named AGENTS.md":
        (gamma / "AGENTS.md").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "AGENTS.md").write_text("# rules\n", encoding="utf-8", newline="\n")
    repo = {
        "no file": gamma,
        "folder named AGENTS.md": gamma,
        "outside the root": outside,
        "the root itself": projects,
    }[case]

    async def flow():
        redis = make_redis()
        with pytest.raises(RepoRefused):
            await enqueue_repo_task(redis, "job", repo, projects_root=projects)
        assert await _queued(redis) == 0

    run(flow())


def test_a_linked_agents_md_is_refused(projects, make_redis, run):
    gamma = projects / "gamma"
    gamma.mkdir()
    try:
        os.symlink(projects / "alpha" / "AGENTS.md", gamma / "AGENTS.md")
    except OSError:
        pytest.skip("this system can't create symlinks")

    async def flow():
        redis = make_redis()
        with pytest.raises(RepoRefused):
            await enqueue_repo_task(redis, "job", gamma, projects_root=projects)
        assert await _queued(redis) == 0

    run(flow())


def test_a_link_inside_the_repo_is_refused_too(projects, make_redis, run):
    gamma = projects / "gamma"
    gamma.mkdir()
    # A file right next to AGENTS.md, so only the link check (not the folder check) can refuse it.
    (gamma / "rules.md").write_text("# rules\n", encoding="utf-8", newline="\n")
    try:
        os.symlink(gamma / "rules.md", gamma / "AGENTS.md")
    except OSError:
        pytest.skip("this system can't create symlinks")

    async def flow():
        redis = make_redis()
        with pytest.raises(RepoRefused):
            await enqueue_repo_task(redis, "job", gamma, projects_root=projects)
        assert await _queued(redis) == 0

    run(flow())


def test_refused_is_a_value_error():
    assert issubclass(RepoRefused, ValueError)
