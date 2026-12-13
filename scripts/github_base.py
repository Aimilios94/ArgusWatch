"""Verify the sole Git comparison base and refresh it from the trusted host."""

import subprocess
from functools import partial
from pathlib import Path

BASE = "refs/remotes/github/master"
LOCAL = "refs/heads/master"
MAIN = Path("C:/Projects/ArgusWatch")
CLONE = Path("C:/Worktrees/ArgusWatch-codex")
GATE = Path("C:/Worktrees/ArgusWatch-gate")


class BaseError(ValueError):
    pass


def require_base(git, ref=BASE):
    """Return the exact direct commit ref. Git's shorthand lookup can fall back to another namespace."""
    if ref != BASE:
        raise BaseError(f"Base must be {BASE}.")
    rows = git("for-each-ref", "--format=%(refname) %(objecttype) %(objectname) %(symref)", LOCAL, BASE)
    tip = None
    for row in rows.splitlines():
        fields = row.split()
        if fields and fields[0] == LOCAL:
            raise BaseError(f"Local master exists ({LOCAL}). Stop and complete the migration.")
        if len(fields) == 3 and fields[:2] == [BASE, "commit"]:
            tip = fields[2]
    if tip is None:
        raise BaseError(f"Missing or invalid base {BASE}. Run the host base refresh.")
    return tip


def refresh(main=MAIN, clone=CLONE, gate=GATE):
    def git(directory, *args):
        return subprocess.run(
            ["git", "-C", str(directory), *args], capture_output=True, check=True, text=True, timeout=60
        ).stdout.strip()

    directories = (main, gate, clone)
    for directory in directories:
        try:
            git(directory, "config", "--local", "merge.directoryRenames", "false")
        except (OSError, subprocess.SubprocessError) as error:
            raise BaseError("Could not disable Git directory rename detection.") from error

    expected = None
    for directory in directories:
        try:
            if directory == clone:
                if git(clone, "remote"):
                    raise BaseError("The Codex clone must have no configured remote.")
                git(clone, "fetch", "--no-tags", "--no-recurse-submodules", main.as_posix(), f"{BASE}:{BASE}")
            else:
                git(directory, "fetch", "--no-tags", "--no-recurse-submodules", "github", f"{LOCAL}:{BASE}")
            tip = require_base(partial(git, directory))
            if expected is not None and tip != expected:
                raise BaseError("The three base commits disagree. Retry the host refresh.")
            expected = tip
        except (BaseError, OSError, subprocess.SubprocessError) as error:
            raise BaseError(f"{directory}: base check failed: {error}") from error
        print(f"{directory}: local master: none, base = github/master: yes")


if __name__ == "__main__":
    try:
        refresh()
    except BaseError as error:
        raise SystemExit(str(error)) from error
