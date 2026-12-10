"""The task queue's front door (MVP item 7): every repo task is enqueued here.

A task is refused unless its repo is a folder under the projects root with its own `AGENTS.md` (a regular file
inside the repo, not a link out of it), so no agent ever works in a repo without rules. The job itself then
runs under the per-repo lock (`backend.app.safety.repo_lock.run_locked`).
"""

from pathlib import Path
from typing import Any

from backend.app.safety.repo_lock import PROJECTS_ROOT, repo_key


class RepoRefused(ValueError):
    """The repo can't take tasks; the message says why, without the caller's arguments."""


def require_agents_md(repo: str | Path, projects_root: Path = PROJECTS_ROOT) -> Path:
    """The repo's resolved folder, if it is under the projects root and has its own `AGENTS.md`."""
    try:
        repo_key(repo, projects_root)
    except ValueError:
        raise RepoRefused("A repo must be a folder under the projects root.") from None
    folder = Path(repo).resolve(strict=True)
    rules = folder / "AGENTS.md"
    try:
        resolved = rules.resolve(strict=True)
    except OSError:
        raise RepoRefused("The repo has no AGENTS.md.") from None
    if rules.is_symlink() or resolved.parent != folder or not resolved.is_file():
        raise RepoRefused("The repo's AGENTS.md must be a regular file in the repo.")
    return folder


async def enqueue_repo_task(
    redis, function: str, repo: str | Path, *args: Any, projects_root: Path = PROJECTS_ROOT, **kwargs: Any
):
    """Enqueue arq job `function(repo, *args)` after the `AGENTS.md` check; the job runs under the repo lock."""
    folder = require_agents_md(repo, projects_root)
    return await redis.enqueue_job(function, str(folder), *args, **kwargs)
