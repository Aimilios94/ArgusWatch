import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from scripts import migration_manifest as migration
from scripts.shared_core import OUTPUT_ROLES, CoreError, render_outputs

ROOT = Path(__file__).resolve().parents[3]
POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")
windows = pytest.mark.skipif(sys.platform != "win32" or not POWERSHELL, reason="Windows PowerShell rehearsal")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], stderr=subprocess.PIPE).decode().strip()


def commit(root):
    git(root, "add", ".")
    git(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "Approved")
    return git(root, "rev-parse", "HEAD")


@pytest.fixture
def checkout(tmp_path):
    root = tmp_path / "rehearsal with spaces"
    shutil.copytree(ROOT / "shared_core", root / "shared_core")
    for relative in (
        *OUTPUT_ROLES,
        *migration.SCRIPTS,
        "docs/learning/expertise/reviewer.md",
    ):
        dest = root / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, dest)
    stand_in = root / "checks/proposed/shared_core/test_roster.py"
    stand_in.parent.mkdir(parents=True, exist_ok=True)
    stand_in.write_bytes(b"def test_stand_in():\n    pass\n")
    for target, source in migration.IMPORTS.items():
        if target in migration.COMMANDS:
            path = root / target
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((root / source).read_bytes())
    (root / ".gitignore").write_bytes(b"runs/\n")
    (root / ".gitattributes").write_bytes(b"* text=auto eol=lf\n")
    git(root, "init", "-b", "feat/rehearsal")
    return root, commit(root)


def test_print_only(checkout):
    root, head = checkout
    before = {path: (root / path).read_bytes() for path in migration.COMMANDS}
    report, _, _ = migration.plan(root, head, "Install")
    assert report["head"] == head
    assert {row["path"] for row in report["files"]} == migration.COMMANDS.keys()
    assert all(row["source"] == migration.COMMANDS[row["path"]] for row in report["files"])
    proposed = "checks/proposed/shared_core/test_roster.py"
    assert migration.lock_operations(root, head) == [
        ["mkdir", str(root / "checks/locked/shared_core")],
        ["git", "-C", str(root), "mv", "-f", proposed, "checks/locked/shared_core/test_roster.py"],
    ]
    assert (root / proposed).is_file()
    assert not (root / "checks/locked").exists()
    assert not (root / "runs").exists()
    assert not git(root, "status", "--short")
    assert all((root / path).read_bytes() == data for path, data in before.items())
    with pytest.raises(CoreError, match="Unexpected HEAD"):
        migration.plan(root, "0" * 40, "Install")


def test_interrupted_manifest(checkout):
    root, head = checkout
    plan, payload, prior = migration.plan(root, head, "Install")
    approved = migration.digest(migration.encode(plan))
    copies = migration.prepare(root, plan, payload, prior)
    assert len(copies) == 3
    with pytest.raises(CoreError, match="Interrupted migration"):
        migration.plan(root, head, "Install")
    with pytest.raises(CoreError, match="staged copy differs"):
        migration.finish(root, head, approved)
    first = plan["files"][0]["path"]
    (root / first).write_bytes(payload[0][1])
    recovery, payload, prior = migration.plan(root, head, "Restore", receipt=approved)
    assert [row["path"] for row in recovery["files"]] == [first]
    for copy in migration.prepare(root, recovery, payload, prior):
        shutil.copyfile(copy["source"], copy["target"])
    migration.finish(root, head, migration.digest(migration.encode(recovery)), "Restore")
    assert not git(root, "status", "--short")
    assert not (root / migration.LOCAL / "active").exists()


def invoke(root, head, operation, *args, check=True):
    return subprocess.run(
        [
            POWERSHELL,
            "-NoProfile",
            "-NonInteractive",
            "-File",
            str(ROOT / migration.SCRIPTS[0]),
            operation,
            "-Root",
            str(root),
            "-ExpectedHead",
            head,
            *args,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=check,
    )


def apply(root, head, operation, *args):
    preview = json.loads(invoke(root, head, operation, *args).stdout)
    invoke(root, head, operation, *args, "-Apply", "-ApprovalDigest", preview["digest"])
    return preview


@windows
def test_temp_install_restore(checkout):
    root, head = checkout
    before = {path: (root / path).read_bytes() for path in {*OUTPUT_ROLES, *migration.COMMANDS}}
    assert invoke(root, "0" * 40, "Install", check=False).returncode
    installed = apply(root, head, "Install")
    assert json.loads(invoke(root, head, "Install").stdout)["manifest"]["files"] == []
    for path, proposal in migration.COMMANDS.items():
        assert (root / path).read_bytes() == before[proposal]
    apply(root, head, "Restore", "-Receipt", installed["digest"])
    assert all((root / path).read_bytes() == data for path, data in before.items())

    dot = root / "runs/dot.md"
    original = (root / migration.DOT).read_bytes()
    dot.write_bytes(original + b"\nReviewed export example.\n")
    imported = apply(root, head, "Import", "-DotExport", str(dot))
    assert (root / migration.DOT).read_bytes() == dot.read_bytes()
    apply(root, head, "Restore", "-Receipt", imported["digest"])
    assert (root / migration.DOT).read_bytes() == original


@windows
def test_selective_install(checkout):
    root, head = checkout
    apply(root, head, "Install")
    commit(root)
    start = root / "shared_core/commands/start-session.md"
    start.write_bytes(start.read_bytes() + b"\nReviewed start step.\n")
    roster = root / "shared_core/roster.toml"
    roster.write_bytes(roster.read_bytes() + b"\n# No assignment change.\n")
    for path, output in render_outputs(root).items():
        (root / path).write_bytes(output.data)
    head = commit(root)
    plan = json.loads(invoke(root, head, "Install").stdout)
    assert [row["path"] for row in plan["manifest"]["files"]] == [".claude/commands/start-session.md"]
    target = root / ".claude/commands/start-session.md"
    target.write_bytes(b"Unreviewed change.\n")
    assert invoke(root, head, "Install", "-Apply", "-ApprovalDigest", plan["digest"], check=False).returncode
    assert target.read_bytes() == b"Unreviewed change.\n"
