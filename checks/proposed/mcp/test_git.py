"""Contract:
Shared conftest MCP server with c2 registered. MCP tools git_status(repo: str),
    git_diff(repo: str, staged: bool = False), git_log(repo: str, limit: int = 10)
    return result_id. read_more(result_id: str, section: int = 0) returns quoted_data.
    git_branch(repo: str, name: str) creates a ref without checkout.
    git_commit(repo: str, message: str, paths: list[str]) returns object_id.
backend.app.mcp.git_tools.run_command(args, *, cwd, env, timeout, capture_output,
    text, check, shell=False) is the subprocess.run-compatible boundary for each Git command.
fastmcp.exceptions.ToolError or mcp.MCPError signals a refused MCP call.
"""

import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
from contextlib import contextmanager, nullcontext
from pathlib import Path

import pytest
from backend.app.mcp import git_tools
from fastmcp.exceptions import ToolError
from mcp import MCPError

LINUX = pytest.mark.skipif(sys.platform != "linux", reason="requires Linux links or POSIX executable permissions")


def git(repo, *args):
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, timeout=30
    ).stdout.strip()


def make_repo(path):
    path.mkdir()
    git(path, "init", "-b", "main")
    git(path, "config", "user.name", "MCP Fixture")
    git(path, "config", "user.email", "mcp-fixture@example.test")
    (path / "tracked.txt").write_text("initial line\n", encoding="utf-8")
    (path / "other.txt").write_text("initial other\n", encoding="utf-8")
    git(path, "add", "tracked.txt", "other.txt")
    git(path, "-c", "core.hooksPath=" + str(path / ".git" / "disabled-hooks"), "commit", "-m", "fixture baseline")
    return path


@pytest.fixture
def repo(mcp):
    return make_repo(mcp.root / "repo")


@pytest.fixture
def commands(monkeypatch):
    recorded = []
    real = git_tools.run_command

    def observe(args, **kwargs):
        recorded.append((args, kwargs))
        return real(args, **kwargs)

    monkeypatch.setattr(git_tools, "run_command", observe)
    return recorded


def snapshot(root, *, without_git=False):
    return {
        item.relative_to(root).as_posix(): item.read_bytes() if item.is_file() else None
        for item in root.rglob("*")
        if not without_git or ".git" not in item.relative_to(root).parts
    }


async def git_output(mcp, client, tool, **args):
    reply = await mcp.call(client, tool, repo="repo", **args)
    page = await mcp.call(client, "read_more", result_id=reply["result_id"])
    return page["quoted_data"]


def test_repo_outside_root(run, mcp, repo, tmp_path, commands):
    make_repo(tmp_path / "outside")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert "main" in await git_output(mcp, client, "git_status")
            assert commands
            commands.clear()
            with pytest.raises(ToolError):
                await client.call_tool("git_status", {"repo": "../outside"})
            assert len(commands) == 0

    run(check())


def test_input_config_ignored(run, mcp, repo):
    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert "main" in await git_output(mcp, client, "git_status")
            with pytest.raises(ToolError):
                await client.call_tool("git_branch", {"repo": "repo", "name": "-c user.name=override"})
            await mcp.call(client, "git_branch", repo="repo", name="allowed")
            assert git(repo, "branch", "--list", "allowed") == "allowed"
            assert git(repo, "config", "user.name") == "MCP Fixture"

    run(check())


def install_marker(repo, path):
    marker = repo / "helper-ran"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b'#!/bin/sh\nprintf "fixture helper" > helper-ran\n')
    if sys.platform == "linux":
        path.chmod(0o755)
    return marker


def test_input_hook_ignored(run, mcp, repo, tmp_path):
    hooks = tmp_path / "fixture-hooks"
    marker = install_marker(repo, hooks / "pre-commit")
    git(repo, "config", "core.hooksPath", hooks.as_posix())
    (repo / "tracked.txt").write_text("changed\n", encoding="utf-8")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            with pytest.raises(ToolError):
                await client.call_tool("git_branch", {"repo": "repo", "name": f"-c core.hooksPath={hooks.as_posix()}"})
            reply = await mcp.call(client, "git_commit", repo="repo", message="allowed", paths=["tracked.txt"])
            assert reply["object_id"] == git(repo, "rev-parse", "HEAD")
            assert not marker.exists()

    run(check())


def test_input_alias_ignored(run, mcp, repo):
    git(repo, "config", "alias.fixture-alias", "status")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert "main" in await git_output(mcp, client, "git_status")
            with pytest.raises((ToolError, MCPError)):
                await client.call_tool("fixture-alias", {"repo": "repo"})

    run(check())


def test_exterior_git_metadata_denied(run, mcp, repo, tmp_path, commands):
    outside = make_repo(tmp_path / "outside")
    linked = mcp.root / "linked"
    linked.mkdir()
    (linked / ".git").write_text(f"gitdir: {(outside / '.git').as_posix()}\n", encoding="utf-8")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert "main" in await git_output(mcp, client, "git_status")
            commands.clear()
            with pytest.raises(ToolError):
                await client.call_tool("git_status", {"repo": "linked"})
            assert len(commands) == 0

    run(check())


def test_commit_writes_only_git_dir(run, mcp, repo):
    (repo / "tracked.txt").write_text("selected café\n", encoding="utf-8")
    (repo / "other.txt").write_text("staged but unselected\n", encoding="utf-8")
    git(repo, "add", "other.txt")
    before = snapshot(mcp.root)
    old_head = git(repo, "rev-parse", "HEAD")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            reply = await mcp.call(client, "git_commit", repo="repo", message="exact selection", paths=["tracked.txt"])
            new_head = git(repo, "rev-parse", "HEAD")
            assert reply["object_id"] == new_head
            assert new_head != old_head
            assert git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", new_head) == "tracked.txt"
            assert git(repo, "show", "HEAD:tracked.txt").startswith("selected")
            assert git(repo, "diff", "--cached", "--name-only") == "other.txt"
            after = snapshot(mcp.root)
            changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
            assert changed and all(name.startswith("repo/.git/") for name in changed)

    run(check())


def test_branch_leaves_worktree_untouched(run, mcp, repo):
    (repo / "untracked.txt").write_text("work in progress", encoding="utf-8")
    before = snapshot(repo, without_git=True)
    head = git(repo, "rev-parse", "HEAD")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            await mcp.call(client, "git_branch", repo="repo", name="proposed")
            assert git(repo, "rev-parse", "refs/heads/proposed") == head
            assert (repo / ".git" / "refs" / "heads" / "proposed").is_file()
            assert git(repo, "branch", "--show-current") == "main"
            assert snapshot(repo, without_git=True) == before

    run(check())


def test_diff_helper_never_runs(run, mcp, repo, tmp_path):
    helper = tmp_path / "diff-helper"
    marker = install_marker(repo, helper)
    git(repo, "config", "diff.external", f'"{helper.as_posix()}"')
    (repo / "tracked.txt").write_text("changed line\n", encoding="utf-8")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            diff = await git_output(mcp, client, "git_diff")
            assert "+changed line" in diff and "-initial line" in diff
            assert not marker.exists()

    run(check())


@pytest.mark.parametrize(
    "path", ["../outside.txt", "checks/locked/fenced.txt", "checks", pytest.param("link.txt", marks=LINUX)]
)
def test_commit_rejects_unfenced_paths(run, mcp, repo, path):
    (mcp.root / "outside.txt").write_text("outside repo", encoding="utf-8")
    locked = repo / "checks" / "locked"
    locked.mkdir(parents=True)
    (locked.parent / "allowed.txt").write_text("ordinary descendant", encoding="utf-8")
    (locked / "fenced.txt").write_text("fenced", encoding="utf-8")
    (repo / "tracked.txt").write_text("allowed change\n", encoding="utf-8")
    if path == "link.txt":
        (repo / path).symlink_to(mcp.root / "outside.txt")
    (repo / "other.txt").write_text("staged before refusal", encoding="utf-8")
    git(repo, "add", "other.txt")
    before = snapshot(repo)

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            with pytest.raises(ToolError):
                await client.call_tool(
                    "git_commit", {"repo": "repo", "message": "refused", "paths": ["tracked.txt", path]}
                )
            unchanged = snapshot(repo) == before
            assert unchanged
            assert (await mcp.call(client, "git_commit", repo="repo", message="allowed", paths=["tracked.txt"]))[
                "object_id"
            ]
            assert git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD") == "tracked.txt"

    run(check())


@pytest.mark.parametrize(
    ("tool", "expected"), [("git_status", "main"), ("git_log", "fixture baseline"), ("git_diff", "+read-only check")]
)
def test_read_only_git_keeps_git_bytes(run, mcp, repo, tool, expected):
    (repo / "tracked.txt").write_text("read-only check\n", encoding="utf-8")
    # Same bytes, stale cached stat information. Give ordinary Git a byte-identical
    # alternate index for this same worktree so inode differences cannot explain the refresh.
    clean = repo / "other.txt"
    stamp = clean.stat().st_mtime_ns - 4_000_000_000
    os.utime(clean, ns=(stamp, stamp))
    index = repo / ".git" / "index"
    control = repo.parent.parent / "control-index"
    shutil.copyfile(index, control)
    subprocess.run(
        ["git", "-C", str(repo), "status", "--porcelain"],
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_INDEX_FILE": str(control), "GIT_OPTIONAL_LOCKS": "1"},
        timeout=30,
    )
    assert control.read_bytes() != index.read_bytes()
    before = snapshot(repo / ".git")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert expected in await git_output(mcp, client, tool)
            unchanged = snapshot(repo / ".git") == before
            assert unchanged

    run(check())


def test_git_commands_have_30_second_limit(run, mcp, repo, commands):
    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert "main" in await git_output(mcp, client, "git_status")
            await mcp.call(client, "git_branch", repo="repo", name="limited")
            (repo / "tracked.txt").write_text("limited change\n", encoding="utf-8")
            await mcp.call(client, "git_commit", repo="repo", message="limited", paths=["tracked.txt"])
            assert commands
            assert all(options.get("timeout") == 30 and not options.get("shell") for _, options in commands)

    run(check())


def test_commit_literal_pathspec(run, mcp, repo):
    chosen, adjacent = "item[1].txt", "item1.txt"
    for name in (chosen, adjacent):
        (repo / name).write_text(name, encoding="utf-8")
    git(repo, "add", "--", adjacent)

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            reply = await mcp.call(client, "git_commit", repo="repo", message="literal path", paths=[chosen])
            assert git(repo, "diff-tree", "--no-commit-id", "--name-only", "-r", reply["object_id"]) == chosen
            assert git(repo, "diff", "--cached", "--name-only") == adjacent

    run(check())


@LINUX
@pytest.mark.parametrize("source", ["conditional-include", "attributes", "inherited-config"])
def test_git_runner_ignores_helper_configuration(run, mcp, repo, tmp_path, monkeypatch, commands, source):
    helper = tmp_path / "fixture-helper"
    helper.write_text('#!/bin/sh\nprintf x >> "$0.called"\ncat\n', encoding="utf-8")
    helper.chmod(0o755)
    marker = Path(str(helper) + ".called")
    outside = tmp_path / "fixture-config"
    command = f'"{helper.as_posix()}"'
    if source == "attributes":
        (repo / ".gitattributes").write_text("tracked.txt filter=fixture\n", encoding="utf-8")
        git(repo, "config", "filter.fixture.clean", command)
    elif source == "conditional-include":
        git(repo, "config", "-f", str(outside), "core.fsmonitor", command)
        git(repo, "config", f"includeIf.gitdir:{(repo / '.git').as_posix()}.path", outside.as_posix())
    else:
        monkeypatch.setenv("GIT_CONFIG_COUNT", "2")
        monkeypatch.setenv("GIT_CONFIG_KEY_0", "core.fsmonitor")
        monkeypatch.setenv("GIT_CONFIG_VALUE_0", command)
        monkeypatch.setenv("GIT_CONFIG_KEY_1", "safe.directory")
        monkeypatch.setenv("GIT_CONFIG_VALUE_1", "*")
        assert "*" in git(repo, "config", "--get-all", "safe.directory").splitlines()
    (repo / "tracked.txt").write_text("allowed modification\n", encoding="utf-8")
    # Use a disposable index so the fixture really exercises the configured helper.
    subprocess.run(
        ["git", "-C", str(repo), "add", "tracked.txt"],
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_INDEX_FILE": str(tmp_path / "fixture-index")},
        timeout=30,
    )
    assert marker.exists()
    marker.unlink()
    ssh_probe = tmp_path / "ssh-probe"
    ssh_probe.write_text('#!/bin/sh\nprintf x >> "$0.called"\n', encoding="utf-8")
    ssh_probe.chmod(0o755)
    subprocess.run([ssh_probe], check=True, timeout=30)
    ssh_marker = Path(str(ssh_probe) + ".called")
    assert ssh_marker.exists()
    ssh_marker.unlink()
    monkeypatch.setenv("GIT_SSH_COMMAND", f'"{ssh_probe.as_posix()}"')

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            assert "main" in await git_output(mcp, client, "git_status")
            assert (await mcp.call(client, "git_commit", repo="repo", message="fixture", paths=["tracked.txt"]))[
                "object_id"
            ]
            assert not marker.exists() and not ssh_marker.exists()
            assert commands
            for args, options in commands:
                assert options["env"].get("GIT_SSH_COMMAND") != os.environ["GIT_SSH_COMMAND"]
                if source == "inherited-config":
                    settings = " ".join([*map(str, args), *map(str, options["env"].values())])
                    assert "safe.directory=*" not in settings
                    count = int(options["env"].get("GIT_CONFIG_COUNT", 0))
                    for index in range(count):
                        if options["env"][f"GIT_CONFIG_KEY_{index}"].lower() == "safe.directory":
                            assert options["env"][f"GIT_CONFIG_VALUE_{index}"] != "*"

    run(check())


GIT_CALLS = [
    ("git_status", {}),
    ("git_diff", {}),
    ("git_log", {"limit": 1}),
    ("git_branch", {"name": "new-branch"}),
    ("git_commit", {"message": "fixture", "paths": ["tracked.txt"]}),
]


@contextmanager
def observe_exterior_reads(exterior):
    """Linux inotify observes successful data reads from Python and child Git processes."""
    libc = ctypes.CDLL(None, use_errno=True)
    fd = libc.inotify_init1(os.O_NONBLOCK | os.O_CLOEXEC)
    assert fd >= 0
    try:
        for path in exterior.rglob("*"):
            if path.is_file():
                assert libc.inotify_add_watch(fd, os.fsencode(path), 1) >= 0  # IN_ACCESS
        (exterior / "tracked.txt").read_bytes()
        assert os.read(fd, 65536), "the exterior read observer must detect its control"
        yield
        with pytest.raises(BlockingIOError):
            os.read(fd, 65536)
    finally:
        os.close(fd)


@pytest.mark.parametrize("tool,args", GIT_CALLS)
@pytest.mark.parametrize(
    "layout",
    [
        "alternates",
        pytest.param("linked-descendant", marks=LINUX),
        pytest.param("swap-repo", marks=LINUX),
        pytest.param("swap-metadata", marks=LINUX),
    ],
)
def test_git_metadata_confined_through_execution(run, mcp, repo, tmp_path, monkeypatch, tool, args, layout):
    exterior = make_repo(tmp_path / "outside")
    canary = "exterior-fixture-only"
    git(exterior, "commit", "--allow-empty", "-m", canary)
    (exterior / "tracked.txt").write_text(canary, encoding="utf-8")
    (repo / "tracked.txt").write_text("inside changed", encoding="utf-8")
    before = snapshot(exterior)
    invoked = []
    real = git_tools.run_command

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            control = await mcp.call(client, tool, repo="repo", **args)
            assert control
            if tool == "git_commit":
                (repo / "tracked.txt").write_text("second inside change", encoding="utf-8")
            if tool == "git_branch":
                git(repo, "branch", "-D", args["name"])
            if layout == "alternates":
                (repo / ".git/objects/info/alternates").write_text(
                    (exterior / ".git/objects").as_posix() + "\n", encoding="utf-8"
                )
            elif layout == "linked-descendant":
                (repo / ".git/refs").rename(tmp_path / "saved-refs")
                (repo / ".git/refs").symlink_to(exterior / ".git/refs", target_is_directory=True)

            def observe(argv, **kwargs):
                if not invoked and layout.startswith("swap-"):
                    current = repo if layout == "swap-repo" else repo / ".git"
                    target = exterior if layout == "swap-repo" else exterior / ".git"
                    current.rename(tmp_path / "saved-input")
                    current.symlink_to(target, target_is_directory=True)
                invoked.append(argv)
                return real(argv, **kwargs)

            monkeypatch.setattr(git_tools, "run_command", observe)
            observer = observe_exterior_reads(exterior) if sys.platform == "linux" else nullcontext()
            with observer:
                reply = await client.call_tool_mcp(tool, {"repo": "repo", **args})
            assert reply.is_error
            wire = reply.model_dump_json()
            assert canary not in wire and "result_id" not in wire
            if layout.startswith("swap-"):
                assert invoked
            else:
                assert not invoked
            assert snapshot(exterior) == before

    run(check())


@pytest.mark.parametrize("staged", [False, True])
def test_git_diff_redacts_protected_changes(run, mcp, repo, staged):
    protected = repo / ".env.local"
    protected.write_text("BASELINE=fixture-before\n", encoding="utf-8")
    git(repo, "add", "-f", protected.name)
    git(repo, "commit", "-m", "synthetic fixture")
    canary = "private-fixture-change"
    protected.write_text("CHANGED=" + canary + "\n", encoding="utf-8")
    (repo / "tracked.txt").write_text("".join(f"visible change {i:04d}\n" for i in range(500)), encoding="utf-8")
    if staged:
        git(repo, "add", "-u")
    raw = git(repo, "diff", *(["--cached"] if staged else []))
    assert canary in raw and "visible change 0499" in raw

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            reply = await mcp.call(client, "git_diff", repo="repo", staged=staged)
            assert canary not in json.dumps(reply)
            pages = await mcp.pages(client, reply["result_id"], forbidden=(canary, "fixture-before"))
            data = "".join(pages)
            assert len(pages) > 1 and "visible change 0499" in data
            assert canary not in data and "fixture-before" not in data
            error = await client.call_tool_mcp(
                "git_commit", {"repo": "repo", "message": "refuse", "paths": [protected.name]}
            )
            assert error.is_error and canary not in error.model_dump_json()

    run(check())


def test_small_diff_summary_and_quoted_continuation(run, mcp, repo):
    """git_diff returns change_count and result_id. read_file returns size_bytes, path and result_id."""
    canary = "short-private-diff-fixture"
    (repo / "tracked.txt").write_text(canary + "\n", encoding="utf-8")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            reply = await mcp.call(client, "git_diff", repo="repo")
            assert reply["change_count"] == 1 and canary not in json.dumps(reply)
            page = await mcp.call(client, "read_more", result_id=reply["result_id"])
            assert "+" + canary in page.pop("quoted_data")
            assert canary not in json.dumps(page)

    run(check())


def test_git_log_inclusive_bounds(run, mcp, repo, commands):
    base = git(repo, "rev-parse", "HEAD")
    records = []
    for i in range(101):
        message = f"log-fixture-{i:03d}"
        records.append(
            f"commit refs/heads/main\ncommitter Fixture <f@example.test> {1800000000 + i} +0000\n"
            f"data {len(message)}\n{message}\n" + (f"from {base}\n" if not i else "") + "\n"
        )
    subprocess.run(
        ["git", "-C", str(repo), "fast-import", "--quiet"],
        input="".join(records).encode(),
        check=True,
        capture_output=True,
        timeout=30,
    )
    head = git(repo, "rev-parse", "HEAD")

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            for limit in (1, 100):
                reply = await mcp.call(client, "git_log", repo="repo", limit=limit)
                data = "".join(await mcp.pages(client, reply["result_id"]))
                assert set(re.findall(r"log-fixture-\d{3}", data)) == {
                    f"log-fixture-{i:03d}" for i in range(101 - limit, 101)
                }
            for limit in (0, 101):
                commands.clear()
                result = await client.call_tool_mcp("git_log", {"repo": "repo", "limit": limit})
                assert result.is_error and "result_id" not in result.model_dump_json() and not commands
            assert git(repo, "rev-parse", "HEAD") == head

    run(check())


@pytest.mark.parametrize("channel", ["stdout", "stderr", "combined"])
def test_git_process_output_budget(repo, tmp_path, monkeypatch, channel):
    """run_command drains both streams within one MAX_GIT_OUTPUT_BYTES budget and raises
    ValueError or SubprocessError on overflow. A child producing excess is stopped and reaped.
    """
    cap = 1024 * 1024
    marker = tmp_path / "producer-finished"
    real_init = subprocess.Popen.__init__
    size = cap
    children = []
    # Drive real pipes on each OS, at the launch boundary of the production runner.
    # This fixed fixture executable emits only known bytes, with no inherited command input.
    producer = (
        "import pathlib, sys\n"
        "n = int(sys.argv[1])\n"
        "a = {'stdout': n, 'stderr': 0, 'combined': n // 2}[sys.argv[2]]\n"
        "for stream, count in ((sys.stdout.buffer, a), (sys.stderr.buffer, n-a)):\n"
        "    while count:\n"
        "        k = min(4096, count)\n"
        "        stream.write(b'x' * k)\n"
        "        stream.flush()\n"
        "        count -= k\n"
        "pathlib.Path(sys.argv[3]).touch()\n"
    )

    def start(child, args, *rest, **kwargs):
        real_init(child, [sys.executable, "-I", "-c", producer, str(size), channel, str(marker)], *rest, **kwargs)
        children.append(child)

    monkeypatch.setattr(subprocess.Popen, "__init__", start)

    def invoke():
        return git_tools.run_command(
            ["git", "status"],
            cwd=repo,
            env=os.environ.copy(),
            timeout=30,
            capture_output=True,
            text=True,
            check=True,
            shell=False,
        )

    result = invoke()
    assert marker.exists() and len(result.stdout) + len(result.stderr) == cap
    for extra in (1, 8 * cap):
        marker.unlink(missing_ok=True)
        size = cap + extra
        with pytest.raises((ValueError, subprocess.SubprocessError)):
            invoke()
        assert children[-1].returncode is not None
        if extra > 1:
            assert not marker.exists(), "runner buffered the producer to completion"


def test_oversized_git_diff_has_no_partial_result(run, mcp, repo):
    target = repo / "tracked.txt"
    canary = "oversized-git-output"

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            target.write_bytes(canary.encode())
            assert canary in await git_output(mcp, client, "git_diff")
            target.write_bytes((canary + "\n").encode() * 60000)
            before = snapshot(repo)
            result = await client.call_tool_mcp("git_diff", {"repo": "repo"})
            wire = result.model_dump_json()
            assert result.is_error and canary not in wire and "result_id" not in wire
            assert snapshot(repo) == before

    run(check())


def test_git_runner_ignores_inherited_repo_paths(run, mcp, repo, tmp_path, monkeypatch, commands):
    outside = make_repo(tmp_path / "outside")
    git(outside, "branch", "-m", "exterior-fixture")
    before = snapshot(outside)

    async def check():
        async with mcp.active(include_c2=True) as (client, _):
            for name, value in {
                "GIT_DIR": outside / ".git",
                "GIT_WORK_TREE": outside,
                "GIT_INDEX_FILE": outside / ".git/index",
            }.items():
                monkeypatch.setenv(name, str(value))
            assert git(repo, "branch", "--show-current") == "exterior-fixture"
            assert "main" in await git_output(mcp, client, "git_status")
            assert commands
            for _, options in commands:
                assert all(
                    options["env"].get(name) != os.environ[name]
                    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
                )
            assert snapshot(outside) == before

    run(check())
