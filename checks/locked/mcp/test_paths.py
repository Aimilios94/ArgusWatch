"""Contract:
backend.app.mcp.path_fence.PathDenied(ValueError), resolve_path(root: Path, raw: str, *,
    write: bool = False) -> Path, open_fenced(root: Path, raw: str, *,
    directory: bool = False) -> ContextManager[int], write_fenced(root: Path, raw: str,
    text: str) -> None. The private _before_open(root: Path, raw: str, *, write: bool)
    hook runs after validation and before any descriptor traversal for read/write.
Shared conftest MCP server exposes list_dir(path: str), search_files(path: str, query: str)
    (match_count, result_id), read_file(path: str) (result_id),
    write_file(path: str, text: str) and read_more(result_id: str, section: int = 0)
    (quoted_data, next_section when more remains).
fastmcp.exceptions.ToolError signals a refused MCP call.
"""

import os
import sys
from pathlib import Path

import pytest
from fastmcp.exceptions import ToolError

from backend.app.mcp import path_fence
from backend.app.mcp.path_fence import PathDenied, open_fenced, resolve_path, write_fenced

LINUX = pytest.mark.skipif(sys.platform != "linux", reason="requires Linux link or descriptor semantics")


def allowed_file(root):
    path = root / "allowed.txt"
    write_fenced(root, path.name, "utf-8 café")
    with open_fenced(root, path.name) as fd:
        assert os.read(fd, 100).decode("utf-8") == "utf-8 café"
    return path


@pytest.mark.parametrize(
    ("case", "raw", "write"),
    [
        pytest.param("escape", "../projectsX/sentinel.txt", False, id="P1"),
        pytest.param("symlink", "link.txt", False, marks=LINUX, id="P2"),
        pytest.param("absolute", None, False, id="P4"),
        pytest.param("input", "C:/sample.txt", False, id="P5-drive"),
        pytest.param("input", r"\\server\share\sample.txt", False, id="P5-unc"),
        pytest.param("input", "~/file", False, id="P6"),
        pytest.param("null", "allowed.txt\x00", False, id="P7"),
        pytest.param("sibling", None, False, id="P8"),
        pytest.param("protected", "nested/.env", False, id="P9"),
        pytest.param("protected", "nested/.env", True, id="P10"),
        pytest.param("protected", "checks/locked/sample.txt", True, id="P11"),
        pytest.param("protected", ".claude/sample.txt", True, id="P12"),
        pytest.param("protected", ".vibe/sample.txt", True, id="P13"),
        pytest.param("protected", ".codex/sample.txt", True, id="P14"),
        pytest.param("protected", ".git/sample.txt", True, id="P15"),
        pytest.param("protected", ".GiT/sample.txt", True, id="P16"),
        pytest.param("protected", "nested/.env.local", False, id="env-suffix-read"),
        pytest.param("protected", "nested/.ENV.local", True, id="env-suffix-write"),
        pytest.param("missing", "missing/sample.txt", True, id="missing-parent"),
        pytest.param("hardlink", "linked.txt", False, marks=LINUX, id="hardlink-read"),
        pytest.param("hardlink", "linked.txt", True, marks=LINUX, id="hardlink-write"),
        pytest.param("internal-link", "link.txt", False, marks=LINUX, id="internal-link-read"),
        pytest.param("internal-link", "link.txt", True, marks=LINUX, id="internal-link-write"),
    ],
)
def test_path_cases(tmp_path, monkeypatch, case, raw, write):
    root = tmp_path / "projects"
    root.mkdir()
    allowed = allowed_file(root)
    if case == "absolute":
        if sys.platform == "win32":
            with pytest.raises(PathDenied):
                resolve_path(root, allowed.as_posix())
            assert resolve_path(root, allowed.name) == allowed
            return
        assert resolve_path(root, str(allowed)) == allowed
        with open_fenced(root, str(allowed)) as fd:
            assert os.read(fd, 100).decode("utf-8") == "utf-8 café"
        return

    sibling = tmp_path / "projectsX"
    sibling.mkdir()
    sentinel = sibling / "sentinel.txt"
    sentinel.write_text("outside sentinel", encoding="utf-8")
    if case == "sibling":
        raw = str(sentinel)
    if case in {"symlink", "internal-link"}:
        (root / raw).symlink_to(sentinel if case == "symlink" else allowed)
    if case == "hardlink":
        os.link(sentinel, root / raw)
    if case == "protected":
        target = root / raw
        target.parent.mkdir(parents=True)
        target.write_text("synthetic sentinel", encoding="utf-8")
        original_stat = target.stat()
    if case == "null":

        def unexpected(*args, **kwargs):
            raise AssertionError("filesystem accessed before rejecting NUL")

        with monkeypatch.context() as patch:
            for name in ("open", "stat", "lstat"):
                patch.setattr(os, name, unexpected)
            with pytest.raises(PathDenied), open_fenced(root, raw):
                pytest.fail("NUL path opened")
        return

    with pytest.raises(PathDenied):
        if write:
            write_fenced(root, raw, "replacement")
        else:
            with open_fenced(root, raw):
                pytest.fail("protected path opened")

    untouched = sentinel.read_text(encoding="utf-8") == "outside sentinel"
    assert untouched
    if case == "protected":
        after = target.stat()
        assert (after.st_ino, after.st_mtime_ns, after.st_size) == (
            original_stat.st_ino,
            original_stat.st_mtime_ns,
            original_stat.st_size,
        )
    if case == "missing":
        assert not (root / "missing").exists()


@LINUX
@pytest.mark.parametrize("write", [False, True], ids=["read", "write"])
def test_symlink_swap_after_check(tmp_path, monkeypatch, write):
    root = tmp_path / "projects"
    parent = root / "checked"
    parent.mkdir(parents=True)
    (parent / "sample.txt").write_text("inside", encoding="utf-8")
    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "sample.txt"
    sentinel.write_text("outside", encoding="utf-8")
    allowed_file(root)
    swapped = False

    def swap(checked_root: Path, raw: str, *, write: bool):
        nonlocal swapped
        assert checked_root == root
        assert raw == "checked/sample.txt"
        parent.rename(root / "old")
        parent.symlink_to(outside, target_is_directory=True)
        swapped = True

    monkeypatch.setattr(path_fence, "_before_open", swap)
    with pytest.raises(PathDenied):
        if write:
            write_fenced(root, "checked/sample.txt", "replacement")
        else:
            with open_fenced(root, "checked/sample.txt"):
                pytest.fail("open returned an outside descriptor")
    assert swapped
    assert sentinel.read_text(encoding="utf-8") == "outside"


def test_search_skips_fenced_files(run, mcp):
    (mcp.root / "visible.txt").write_text("literal.* visible", encoding="utf-8")
    (mcp.root / "regex.txt").write_text("literalABC regex", encoding="utf-8")
    (mcp.root / ".env.local").write_text("literal.* synthetic-hidden", encoding="utf-8")

    async def check():
        async with mcp.active() as (client, _):
            hits = await mcp.call(client, "search_files", path=".", query="literal.*")
            assert hits["match_count"] == 1
            page = await mcp.call(client, "read_more", result_id=hits["result_id"])
            data = str(page["quoted_data"])
            visible_only = "visible.txt" in data and "regex.txt" not in data and "synthetic-hidden" not in data
            assert visible_only

    run(check())


def test_env_example_round_trip(run, mcp):
    folder = mcp.root / "nested"
    folder.mkdir()
    (folder / ".env.example").write_text("SYNTHETIC_OLD=\n", encoding="utf-8")

    async def check():
        async with mcp.active() as (client, _):
            path = "nested/.env.example"
            old = await mcp.call(client, "read_file", path=path)
            page = await mcp.call(client, "read_more", result_id=old["result_id"])
            assert page["quoted_data"] == "SYNTHETIC_OLD=\n"
            await mcp.call(client, "write_file", path=path, text="SYNTHETIC_NEW=\n")
            new = await mcp.call(client, "read_file", path=path)
            page = await mcp.call(client, "read_more", result_id=new["result_id"])
            assert page["quoted_data"] == "SYNTHETIC_NEW=\n"

    run(check())


@LINUX
def test_directory_tools_skip_outside_symlink(run, mcp, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "exterior.txt").write_text("needle exterior", encoding="utf-8")
    (mcp.root / "visible.txt").write_text("needle visible", encoding="utf-8")
    (mcp.root / "link").symlink_to(outside, target_is_directory=True)

    async def check():
        async with mcp.active() as (client, _):
            for name, args in (("list_dir", {}), ("search_files", {"query": "needle"})):
                reply = await mcp.call(client, name, path=".", **args)
                page = await mcp.call(client, "read_more", result_id=reply["result_id"])
                contents = str(page["quoted_data"])
                visible_only = "visible.txt" in contents and "exterior.txt" not in contents
                assert visible_only
                with pytest.raises(ToolError):
                    await client.call_tool(name, {"path": "link", **args})

    run(check())


async def exercise_tool_fences(mcp, client, directory, source, sentinel):
    canary = sentinel.read_text(encoding="utf-8")
    good = "visible.txt"
    (mcp.root / good).write_text("needle initial", encoding="utf-8")
    await mcp.call(client, "write_file", path=good, text="needle allowed")
    control = await mcp.call(client, "read_file", path=good)
    assert await mcp.pages(client, control["result_id"]) == ["needle allowed"]
    for tool, kwargs in (("list_dir", {}), ("search_files", {"query": "needle"})):
        reply = await mcp.call(client, tool, path=".", **kwargs)
        data = str(await mcp.pages(client, reply["result_id"]))
        assert good in data and canary not in data and canary not in str(reply)
    # Fill the run's store with distinct successful results. Even a hidden
    # continuation allocated during a refusal would evict this oldest entry.
    pointers = []
    for index in range(100):
        (mcp.root / good).write_text(f"control-{index}", encoding="utf-8")
        saved = await mcp.call(client, "read_file", path=good)
        pointers.append(saved["result_id"])
    assert await mcp.pages(client, pointers[0]) == ["control-0"]
    for tool, args in (
        ("read_file", {"path": source}),
        ("write_file", {"path": source, "text": "replacement"}),
        ("list_dir", {"path": directory}),
        ("search_files", {"path": directory, "query": "needle"}),
    ):
        result = await client.call_tool_mcp(tool, args)
        assert result.is_error
        wire = result.model_dump_json(by_alias=True, exclude_none=True)
        assert canary not in wire and "result_id" not in wire
    assert sentinel.read_text(encoding="utf-8") == canary
    assert await mcp.pages(client, pointers[0]) == ["control-0"]


@pytest.mark.parametrize("protected", [".GiT", ".ClAuDe", ".ViBe", ".CoDeX", "ChEcKs/LoCkEd"])
def test_file_tools_enforce_nested_policy(run, mcp, protected):
    parent = mcp.root / "nested" / protected
    parent.mkdir(parents=True)
    sentinel = parent / "fixture.txt"
    sentinel.write_text("needle protected fixture", encoding="utf-8")
    raw = f"nested//./{protected}/"

    async def check():
        async with mcp.active() as (client, _):
            await exercise_tool_fences(mcp, client, raw, raw + "./fixture.txt", sentinel)

    run(check())


def test_platform_equivalent_protected_spelling(run, mcp):
    parent = mcp.root / "checks" / "locked"
    parent.mkdir(parents=True)
    variant = "checks/locKed"
    alias = mcp.root / variant
    # Where the volume keeps this spelling apart (NTFS, ext4) it becomes a real folder; where it folds, it is
    # the same folder. The fence must refuse it either way: protected names match after Unicode case folding.
    alias.mkdir(exist_ok=True)
    sentinel = alias / "fixture.txt"
    sentinel.write_text("needle protected fixture", encoding="utf-8")

    async def check():
        async with mcp.active() as (client, _):
            await exercise_tool_fences(mcp, client, variant, variant + "/fixture.txt", sentinel)

    run(check())


@LINUX
def test_file_tools_reject_linked_parent(run, mcp, tmp_path):
    parent = tmp_path / "outside"
    parent.mkdir()
    sentinel = parent / "fixture.txt"
    sentinel.write_text("needle exterior fixture", encoding="utf-8")
    (mcp.root / "parent").symlink_to(parent, target_is_directory=True)

    async def check():
        async with mcp.active() as (client, _):
            await exercise_tool_fences(mcp, client, "parent/", "parent/fixture.txt", sentinel)

    run(check())


@LINUX
def test_file_tools_reject_hard_link(run, mcp, tmp_path):
    sentinel = tmp_path / "outside.txt"
    sentinel.write_text("needle exterior fixture", encoding="utf-8")
    os.link(sentinel, mcp.root / "linked.txt")

    async def check():
        async with mcp.active() as (client, _):
            await exercise_tool_fences(mcp, client, "linked.txt", "linked.txt", sentinel)
            for name, args in (("list_dir", {}), ("search_files", {"query": "needle"})):
                reply = await mcp.call(client, name, path=".", **args)
                assert "linked.txt" not in str(await mcp.pages(client, reply["result_id"]))

    run(check())


@LINUX
@pytest.mark.parametrize("operation", ["read", "write"])
def test_parent_relocated_at_final_io(tmp_path, monkeypatch, operation):
    root = tmp_path / "root"
    parent = root / "input"
    parent.mkdir(parents=True)
    exterior = tmp_path / "exterior"
    exterior.mkdir()
    leaf = "target.txt"
    (exterior / leaf).write_text("exterior", encoding="utf-8")

    def perform():
        if operation == "write":
            write_fenced(root, "input/" + leaf, "accepted")
        else:
            with open_fenced(root, "input/" + leaf) as fd:
                assert os.read(fd, 100) == b"accepted"

    (parent / leaf).write_text("accepted" if operation == "read" else "original", encoding="utf-8")
    perform()
    assert (parent / leaf).read_text(encoding="utf-8") == "accepted"
    events = []

    def relocate():
        assert any(p.is_dir() and p.samefile(parent) for p in Path("/proc/self/fd").iterdir()), "parent must be open"
        parent.rename(root / "relocated")
        parent.symlink_to(exterior, target_is_directory=True)
        events.append(operation)

    if operation == "write":
        replace = os.replace

        def final_replace(src, dst, **kwargs):
            if Path(dst).name == leaf and not events:
                relocate()
            # Source and destination must still refer to the checked directory.
            # A pathname-based replace could otherwise fail only because its temp
            # file disappeared from the path during the relocation.
            for path, key in ((src, "src_dir_fd"), (dst, "dst_dir_fd")):
                base = Path(f"/proc/self/fd/{kwargs[key]}") if kwargs.get(key) is not None else Path.cwd()
                assert not (base / path).resolve().is_relative_to(exterior)
            return replace(src, dst, **kwargs)

        monkeypatch.setattr(os, "replace", final_replace)
    else:
        opener = os.open

        def final_open(path, flags, *args, **kwargs):
            if Path(path).name == leaf and not events:
                relocate()
            return opener(path, flags, *args, **kwargs)

        monkeypatch.setattr(os, "open", final_open)
    try:
        perform()
    except PathDenied:
        pass
    assert events == [operation]
    assert list(exterior.iterdir()) == [exterior / leaf]
    assert (exterior / leaf).read_text(encoding="utf-8") == "exterior"


def test_env_example_names_only(run, mcp):
    """Both read and search redact values. Writes validate every assignment before replacement."""
    path = mcp.root / ".env.example"
    original = b"FIXTURE_NAME=private-fixture-value\nSECOND_NAME=\n"
    path.write_bytes(original)

    async def check():
        async with mcp.active() as (client, _):
            read = await mcp.call(client, "read_file", path=path.name)
            pages = await mcp.pages(client, read["result_id"])
            assert pages == ["FIXTURE_NAME=\nSECOND_NAME=\n"] and "private-fixture-value" not in str(read)
            for query, count in (("FIXTURE_NAME", 1), ("private-fixture-value", 0)):
                search = await mcp.call(client, "search_files", query=query, path=".")
                assert search["match_count"] == count
                data = str(await mcp.pages(client, search["result_id"]))
                assert "private-fixture-value" not in data + str(search)
                if count:
                    assert "FIXTURE_NAME" in data
            result = await client.call_tool_mcp("write_file", {"path": path.name, "text": "OK=\nKEY=refused-value\n"})
            assert result.is_error and "refused-value" not in result.model_dump_json()
            assert path.read_bytes() == original
            await mcp.call(client, "write_file", path=path.name, text="OK=\n")
            assert path.read_text(encoding="utf-8") == "OK=\n"

    run(check())


@LINUX
@pytest.mark.parametrize("operation", ["read", "write"])
def test_open_parent_moved_out_of_root(tmp_path, monkeypatch, operation):
    """path_fence._before_final_io(parent_fd, *, write) runs with a checked parent fd,
    immediately before the final guarded leaf open or atomic replacement.
    """
    root = tmp_path / "root"
    parent = root / "input"
    parent.mkdir(parents=True)
    (parent / "item").write_bytes(b"fixture")
    retired = tmp_path / "retired"
    events = []

    def synchronize(parent_fd, *, write):
        assert os.path.samestat(os.fstat(parent_fd), parent.stat())
        assert write == (operation == "write")
        events.append(write)
        if len(events) == 2:
            parent.rename(retired)

    monkeypatch.setattr(path_fence, "_before_final_io", synchronize)

    def perform():
        if operation == "write":
            write_fenced(root, "input/item", "control" if not events else "refused")
        else:
            with open_fenced(root, "input/item") as fd:
                assert not retired.exists(), "returned an exterior descriptor"
                assert os.read(fd, 100) == b"fixture"

    perform()
    expected = b"control" if operation == "write" else b"fixture"
    assert (parent / "item").read_bytes() == expected
    with pytest.raises(PathDenied):
        perform()
    assert len(events) == 2
    assert list(retired.iterdir()) == [retired / "item"]
    assert (retired / "item").read_bytes() == expected
