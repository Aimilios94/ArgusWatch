"""Generate or check the shared-core delivery files in an explicit checkout."""

import argparse
import os
import sys
import tempfile
from pathlib import Path, PurePosixPath
from uuid import uuid4

if __package__:
    from . import core_events
    from .shared_core import (
        HEADER,
        OUTPUT_ROLES,
        CoreError,
        checked_path,
        delivery_digest,
        header_offset,
        render_outputs,
    )
else:
    import core_events

    from shared_core import (
        HEADER,
        OUTPUT_ROLES,
        CoreError,
        checked_path,
        delivery_digest,
        header_offset,
        render_outputs,
    )


def managed(data):
    try:
        return HEADER.match(data, header_offset(data)) is not None
    except CoreError:
        return False


def obsolete_outputs(root):
    directories = {PurePosixPath(output).parent.as_posix() for output in OUTPUT_ROLES}
    for directory in sorted(directories):
        path = checked_path(root, directory)
        if not path.is_dir():
            continue
        for item in sorted(path.iterdir()):
            relative = item.relative_to(root).as_posix()
            name = item.name.casefold()
            reserved = name in {".env", ".git"} or (name.startswith(".env.") and name != ".env.example")
            if relative in OUTPUT_ROLES or reserved:
                continue
            if item.is_symlink() or item.is_junction() or not item.is_file():
                continue
            checked_path(root, relative)
            with item.open("rb") as stream:
                line = stream.readline(256).replace(b"\r\n", b"\n")
                if line == b"---\n":
                    for line in stream:
                        if line in (b"---\n", b"---\r\n"):
                            line = stream.readline(256).replace(b"\r\n", b"\n")
                            break
                    else:
                        continue
            if HEADER.fullmatch(line):
                yield relative


def stage(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, filename = tempfile.mkstemp(dir=path.parent)
    temporary = Path(filename)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except OSError:
        temporary.unlink(missing_ok=True)
        raise
    return temporary


def existing_bytes(path):
    if not path.exists():
        return None
    if not path.is_file():
        raise CoreError(f"{path.name}: refusing a non-regular output")
    return path.read_bytes()


def generate(root, *, write=False, report=print, event=None):
    """Return 0 for current/success, 1 for drift and 2 for invalid input or I/O."""
    staged = {}
    try:
        outputs = render_outputs(root)
        if event is not None:
            event["digests"] = {path: delivery_digest(output.data) for path, output in outputs.items()}
        obsolete = list(obsolete_outputs(root))
        changes = {}
        drift = bool(obsolete)
        for relative in obsolete:
            report(f"OBSOLETE {relative}")
            if event is not None:
                event["drift"].append({"path": relative, "role": "unassigned", "reason": "obsolete", "pending": False})
        for relative, output in outputs.items():
            path = checked_path(root, relative)
            old = existing_bytes(path)
            report(f"INPUTS {relative}: {', '.join(output.dependencies) or '(fixed template)'}")
            if old == output.data:
                continue
            drift = True
            if event is not None:
                event["drift"].append(
                    {
                        "path": relative,
                        "role": OUTPUT_ROLES[relative] or "builder",
                        "reason": "missing" if old is None else "content",
                        "pending": False,
                    }
                )
            if not write:
                report(f"STALE {relative}: {'missing' if old is None else 'content'}")
                continue
            if old is not None and not managed(old):
                raise CoreError(f"{relative}: refusing to overwrite an unrecognized file")
            changes[path] = (old, output.data)
        if not write:
            return int(drift)
        if obsolete:
            return 1
        for path, (_, data) in changes.items():
            staged[path] = stage(path, data)
        for path, (old, _) in changes.items():
            checked_path(root, path.relative_to(root).as_posix())
            current = existing_bytes(path)
            if current != old:
                raise CoreError(f"{path.relative_to(root)}: changed during generation")
        for path, temporary in staged.items():
            os.replace(temporary, path)
            if event is not None:
                event["changed"] += 1
            report(f"WROTE {path.relative_to(root).as_posix()}")
        return 0
    except (OSError, ValueError) as error:
        report(f"INVALID {error}")
        return 2
    finally:
        for temporary in staged.values():
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--run", type=Path, help="local event directory (default <root>/runs/core)")
    args = parser.parse_args(argv)
    root = args.root.absolute()
    event = {"digests": {}, "drift": [], "changed": 0}
    result = generate(root, write=args.write, event=event)
    run = args.run or root / "runs/core"
    operation = uuid4().hex
    head = None
    try:
        head = core_events.current_head(root)
        core_events.record(
            run,
            operation=operation,
            head=head,
            mode="write" if args.write else "check",
            success=result == 0,
            **event,
        )
    except OSError:
        print("CORE instrumentation unavailable.", file=sys.stderr)
        core_events.note_failure(root / "runs/gate", run=run.name, head=head, operation=operation)
    return result


if __name__ == "__main__":
    sys.exit(main())
