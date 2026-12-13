import subprocess

import pytest

from scripts import github_base


def git(root, *args):
    return subprocess.run(
        [
            "git",
            "-C",
            str(root),
            "-c",
            "user.name=Merge Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "-c",
            "commit.gpgsign=false",
            *map(str, args),
        ],
        capture_output=True,
        check=True,
        text=True,
        timeout=30,
    ).stdout.strip()


@pytest.fixture
def checkouts(tmp_path):
    main, gate, clone, upstream = (tmp_path / name for name in ("main", "gate", "clone", "upstream"))
    git(tmp_path, "init", "--bare", upstream)
    git(tmp_path, "init", "-b", "seed", main)
    (main / "proposed").mkdir()
    (main / "proposed" / "existing.txt").write_bytes(b"existing\n")
    git(main, "add", "proposed")
    git(main, "commit", "-m", "Seed proposed directory")
    git(main, "remote", "add", "github", upstream)
    git(main, "push", "github", "HEAD:refs/heads/master")
    for checkout in (gate, clone):
        git(tmp_path, "clone", "--branch", "seed", main, checkout)
        git(checkout, "remote", "remove", "origin")
    git(gate, "remote", "add", "github", upstream)
    for checkout in (main, gate, clone):
        git(checkout, "config", "--local", "merge.directoryRenames", "true")
    return main, clone, gate


@pytest.mark.parametrize("fetch_fails", [False, True])
def test_refresh_disables_directory_renames_in_all_checkouts(checkouts, fetch_fails):
    main, _, _ = checkouts
    if fetch_fails:
        git(main, "update-ref", "-d", "refs/remotes/github/master")
        git(main, "remote", "remove", "github")
        with pytest.raises(github_base.BaseError, match="base check failed"):
            github_base.refresh(*checkouts)
    else:
        github_base.refresh(*checkouts)

    for checkout in checkouts:
        assert git(checkout, "config", "--local", "--get", "merge.directoryRenames") == "false"


def test_merge_keeps_new_file_in_original_directory(checkouts):
    _, clone, _ = checkouts
    github_base.refresh(*checkouts)
    git(clone, "branch", "add-file")
    (clone / "locked").mkdir()
    git(clone, "mv", "proposed/existing.txt", "locked/existing.txt")
    git(clone, "commit", "-m", "Move existing file into locked directory")

    git(clone, "switch", "add-file")
    (clone / "proposed" / "new.txt").write_bytes(b"new proposed file\n")
    git(clone, "add", "proposed/new.txt")
    git(clone, "commit", "-m", "Add new proposed file")
    git(clone, "switch", "seed")
    git(clone, "merge", "--no-edit", "add-file")

    assert git(clone, "ls-tree", "-r", "--name-only", "HEAD").splitlines() == [
        "locked/existing.txt",
        "proposed/new.txt",
    ]
