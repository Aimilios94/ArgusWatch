"""Plan and verify the owner migration. The PowerShell entry point stages copies."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .shared_core import OUTPUT_ROLES, CoreError, checked_path, render_outputs
else:
    from shared_core import OUTPUT_ROLES, CoreError, checked_path, render_outputs

COMMANDS = {
    f".claude/commands/{name}.md": f"docs/generated/claude/commands/{name}.md"
    for name in ("start-session", "end-session", "review-gate")
}
DOT = "shared_core/relay/checklist.md"
IMPORTS = {
    "AGENTS.md": "shared_core/rules/agents.md",
    "docs/prompts/codex/start-session.md": "shared_core/commands/coder/start-session.md",
    "docs/prompts/codex/end-session.md": "shared_core/commands/coder/end-session.md",
    **{path: f"shared_core/commands/{Path(path).name}" for path in COMMANDS},
}
DESTINATIONS = {"Install": {*OUTPUT_ROLES, *COMMANDS}, "Import": {*IMPORTS.values(), DOT}}
TESTS = (
    "roster",
    "generation",
    "delivery",
    "core_gate",
    "migration",
    "core_events",
    "lesson_evidence",
    "harvest_signals",
    "learning_review",
)
LOCAL = "runs/shared-core-migration"
SCRIPTS = ("scripts/migrate_shared_core.ps1", "scripts/migration_manifest.py")
SHA = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})\Z")
DIGEST = re.compile(r"[a-f0-9]{64}\Z")


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")).encode("ascii")


def read(root, relative):
    path = checked_path(root, relative)
    if not path.exists():
        return None
    if not path.is_file():
        raise CoreError(f"{relative}: expected a regular file")
    return path.read_bytes()


def git(root, *args, check=True):
    result = subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root), *args],
        capture_output=True,
        check=False,
    )
    if result.returncode and check:
        raise CoreError(f"Git {args[0]} refused in {root}")
    return result


def tracked(root, head, relative):
    entries = git(root, "ls-tree", "-z", head, "--", relative).stdout
    if not entries:
        return None
    info, name = entries.rstrip(b"\0").split(b"\t", 1)
    mode, kind, oid = info.split()
    if name != relative.encode("utf-8") or mode not in {b"100644", b"100755"} or kind != b"blob":
        raise CoreError(f"{relative}: expected a tracked regular file")
    return git(root, "cat-file", "blob", oid.decode("ascii")).stdout


def require_head(root, head):
    if not SHA.fullmatch(head) or git(root, "rev-parse", "--verify", "HEAD").stdout.strip().decode("ascii") != head:
        raise CoreError("Unexpected HEAD. Use the full reviewed commit ID.")
    if Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").stdout.rstrip(b"\r\n"))).resolve() != root:
        raise CoreError("Checkout root does not match Git root.")


def clean_except(root, allowed):
    fields = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames").stdout.split(b"\0")
    for item in fields[:-1]:
        state, path = item[:2], item[3:].decode("utf-8")
        # Refuse staged and conflicted changes, including in otherwise managed paths.
        if path not in allowed or state not in {b" M", b" D", b"??"}:
            raise CoreError(f"Unrelated or staged change: {path}")


def required(data, relative):
    if not data:
        raise CoreError(f"{relative}: incomplete migration input")
    return data


def normal(data):
    return data if data is None else data.replace(b"\r\n", b"\n")


def install(root, head):
    rendered = render_outputs(root)
    changes = {}
    for relative, output in rendered.items():
        data = required(tracked(root, head, relative), relative)
        if data != output.data:
            raise CoreError(f"{relative}: tracked output differs from the renderer")
        changes[relative] = (data, relative)
    for target, proposal in COMMANDS.items():
        required(tracked(root, head, target), target)
        changes[target] = (rendered[proposal].data, proposal)
    return changes


def import_sources(root, source_head, dot_export):
    changes, inputs = {}, {}
    for original, source in IMPORTS.items():
        legacy = required(tracked(root, source_head, original), original)
        inputs[original] = digest(legacy)
        # A revision carrying the approved extraction supplies its factored body.
        factored = tracked(root, source_head, source)
        changes[source] = (
            (factored, f"{source_head}:{source}") if factored is not None else (legacy, f"{source_head}:{original}")
        )
    if dot_export is not None:
        # The export is an explicit regular file in this checkout's ignored handoff area.
        relative = dot_export.relative_to(root).as_posix()
        if not relative.startswith("runs/") or dot_export.name.startswith(".") or relative.startswith(LOCAL + "/"):
            raise CoreError("Put the approved Dot export in runs/ and name it explicitly.")
        data = normal(required(read(root, relative), relative))
        value = data.decode("utf-8")
        if value.startswith("\ufeff") or not all(f"Review checklist point {n}" in value for n in (11, 12)):
            raise CoreError("Dot export must be UTF-8 without BOM and include checklist points 11 and 12.")
        changes[DOT] = (data, relative)
    return changes, inputs


def receipt_plan(root, receipt):
    if not receipt or not DIGEST.fullmatch(receipt):
        raise CoreError("Restore requires the approved Install or Import digest as Receipt.")
    for name in ("active", receipt):
        directory = f"{LOCAL}/{name}"
        data = read(root, f"{directory}/plan.json")
        if data:
            report = json.loads(data)
            if digest(encode(report)) == receipt:
                return directory, report
    raise CoreError("No matching migration receipt or interrupted operation.")


def restore(root, head, receipt):
    directory, saved = receipt_plan(root, receipt)
    if saved["root"] != str(root) or saved["head"] != head or saved["operation"] not in {"Install", "Import"}:
        raise CoreError("Restore receipt belongs to a different checkout, HEAD or operation.")
    changes = {}
    for index, row in enumerate(saved["files"]):
        target = row["path"]
        if target not in DESTINATIONS[saved["operation"]]:
            raise CoreError("Unlisted restore destination.")
        before = None if row["before"] is None else read(root, f"{directory}/before-{index}")
        if digest(before) != row["before"]:
            raise CoreError(f"{target}: damaged restore backup")
        current = read(root, target)
        if digest(current) not in {row["before"], row["after"]}:
            raise CoreError(f"{target}: edited after migration")
        changes[target] = (before, f"{directory}/before-{index}")
    return directory, changes


def plan(root, head, operation, *, dot_export=None, receipt=None, source_head=None):
    require_head(root, head)
    if source_head and (operation != "Import" or not SHA.fullmatch(source_head)):
        raise CoreError("SourceHead must be a full approved commit ID for Import.")
    if (dot_export is not None and operation != "Import") or (receipt and operation != "Restore"):
        raise CoreError("Use DotExport with Import and Receipt with Restore.")
    interrupted = checked_path(root, f"{LOCAL}/active").exists()
    if interrupted and operation != "Restore":
        raise CoreError("Interrupted migration. Use Restore with its approved receipt digest.")
    inputs = {}
    if operation == "Restore":
        restore_from, changes = restore(root, head, receipt)
        if interrupted and restore_from != f"{LOCAL}/active":
            raise CoreError("Restore the interrupted migration first.")
    else:
        restore_from = None
        if operation == "Install":
            changes = install(root, head)
        else:
            source_head = source_head or head
            changes, inputs = import_sources(root, source_head, dot_export)
    clean_except(root, changes)
    rows, payloads, applied, pending = [], [], [], []
    for target, (desired, source) in sorted(changes.items()):
        current = read(root, target)
        if operation != "Restore":
            old = tracked(root, head, target)
            if current != desired and normal(current) != old:
                raise CoreError(f"{target}: current bytes differ from both approved versions")
            if old != desired:
                (applied if current == desired else pending).append(target)
        if current == desired:
            continue
        rows.append({"path": target, "source": source, "before": digest(current), "after": digest(desired)})
        payloads.append((current, desired))
    if applied and pending:
        raise CoreError("Some migration files already changed. Restore the interrupted operation first.")
    report = {
        "root": str(root),
        "head": head,
        "operation": operation,
        "receipt": receipt,
        "files": rows,
        "interrupted": interrupted,
        "source_head": source_head,
        "inputs": inputs,
        "scripts": {path: digest(required(read(root, path), path)) for path in SCRIPTS},
    }
    return report, payloads, restore_from


def prepare(root, report, payloads, restore_from):
    parent = checked_path(root, LOCAL)
    parent.mkdir(parents=True, exist_ok=True)
    # Keep the original receipt intact until all restore destinations pass their post-check.
    stage = f"restore-{digest(encode(report))}" if restore_from else "active"
    directory = checked_path(root, f"{LOCAL}/{stage}")
    if restore_from and directory.exists():
        if read(root, f"{LOCAL}/{stage}/plan.json") != encode(report):
            raise CoreError("Stale restore stage does not match approval.")
        shutil.rmtree(directory)
    with TemporaryDirectory(dir=parent, prefix="prepare-") as temporary:
        staging = Path(temporary) / "transaction"
        staging.mkdir()
        (staging / "plan.json").write_bytes(encode(report))
        copies = []
        for index, (before, after) in enumerate(payloads):
            if before is not None:
                (staging / f"before-{index}").write_bytes(before)
            if after is not None:
                source, target = f"payload-{index}", f"copy-{index}"
                (staging / source).write_bytes(after)
                copies.append({"source": str(directory / source), "target": str(directory / target)})
        staging.rename(directory)
    return copies


def archive(root, relative, approved, report):
    receipt = checked_path(root, f"{LOCAL}/{approved}")
    staged = checked_path(root, relative)
    if receipt.exists():
        if read(root, f"{LOCAL}/{approved}/plan.json") != encode(report):
            raise CoreError("Existing migration receipt differs from approval.")
        shutil.rmtree(staged)
    else:
        staged.rename(receipt)


def finish(root, head, approved, operation="Install"):
    require_head(root, head)
    if not approved or not DIGEST.fullmatch(approved):
        raise CoreError("Expected the approved migration digest.")
    stage = f"restore-{approved}" if operation == "Restore" else "active"
    relative = f"{LOCAL}/{stage}"
    report = json.loads(required(read(root, f"{relative}/plan.json"), "migration plan"))
    if (report["root"], report["head"], report["operation"]) != (str(root), head, operation) or (
        digest(encode(report)) != approved
    ):
        raise CoreError("Staged plan differs from the approved digest.")
    for script, expected in report["scripts"].items():
        if script not in SCRIPTS or digest(read(root, script)) != expected:
            raise CoreError("Migration script changed after approval.")
    allowed = DESTINATIONS["Install"] | DESTINATIONS["Import"] if operation == "Restore" else DESTINATIONS[operation]
    rows = report["files"]
    clean_except(root, {row["path"] for row in rows})
    for index, row in enumerate(rows):
        path = row["path"]
        if path not in allowed or digest(read(root, path)) != row["before"]:
            raise CoreError(f"{path}: destination changed after approval")
        if digest(read(root, f"{relative}/copy-{index}")) != row["after"]:
            raise CoreError(f"{path}: staged copy differs from approved bytes")
    for index, row in enumerate(rows):
        path = checked_path(root, row["path"])
        if digest(read(root, row["path"])) != row["before"]:
            raise CoreError(f"{row['path']}: concurrent edit during publication")
        if row["after"] is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            os.replace(checked_path(root, f"{relative}/copy-{index}"), path)
    for row in rows:
        if digest(read(root, row["path"])) != row["after"]:
            raise CoreError(f"{row['path']}: post-copy verification failed")
    if operation == "Restore" and report["interrupted"]:
        original, original_report = receipt_plan(root, report["receipt"])
        if original == f"{LOCAL}/active":
            archive(root, original, report["receipt"], original_report)
    archive(root, relative, approved, report)


def lock_operations(root, head):
    moves = [
        ["git", "-C", str(root), "mv", "-f", proposed, f"checks/locked/shared_core/test_{name}.py"]
        for name in TESTS
        if tracked(root, head, proposed := f"checks/proposed/shared_core/test_{name}.py") is not None
    ]
    if moves and not checked_path(root, "checks/locked/shared_core").is_dir():
        return [["mkdir", str(root / "checks/locked/shared_core")], *moves]
    return moves


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("plan", "prepare", "finish"))
    parser.add_argument("operation", choices=("Import", "Install", "Restore"))
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--receipt")
    parser.add_argument("--source-head")
    parser.add_argument("--dot-export", type=Path)
    parser.add_argument("--approved")
    args = parser.parse_args(argv)
    try:
        root = args.root.absolute()
        if root.resolve() != root or root.is_symlink() or root.is_junction():
            raise CoreError("Use a regular unlinked checkout root.")
        if args.step == "finish":
            finish(root, args.head, args.approved, args.operation)
            print("Verified every migration destination.")
            return 0
        report, payloads, restore_from = plan(
            root,
            args.head,
            args.operation,
            dot_export=args.dot_export,
            receipt=args.receipt,
            source_head=args.source_head,
        )
        approved = digest(encode(report))
        if args.step == "prepare":
            if args.approved != approved:
                raise CoreError("Approval digest does not match the reviewed operation list.")
            result = {"copies": prepare(root, report, payloads, restore_from), "digest": approved}
        else:
            result = {"manifest": report, "digest": approved, "print_only": lock_operations(root, args.head)}
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"Migration refused: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
