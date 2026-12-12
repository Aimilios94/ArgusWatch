"""Generate or check the shared-core delivery files in an explicit checkout."""

import argparse
import os
import sys
import tempfile
from pathlib import Path, PurePosixPath

if __package__:
    from .shared_core import HEADER, OUTPUT_ROLES, CoreError, checked_path, header_offset, render_outputs
else:
    from shared_core import HEADER, OUTPUT_ROLES, CoreError, checked_path, header_offset, render_outputs


def managed(data):
    try:
        return HEADER.match(data, header_offset(data)) is not None
    except CoreError:
        return False


def obsolete_outputs(root):
    directories = {PurePosixPath(output).parent.as_posix() for output in OUTPUT_ROLES}
    for directory in sorted(directories - {"."}):
        path = checked_path(root, directory)
        if not path.is_dir():
            continue
        for item in sorted(path.glob("*.md")):
            relative = item.relative_to(root).as_posix()
            if relative in OUTPUT_ROLES or item.is_symlink() or item.is_junction():
                continue
            checked_path(root, relative)
            if item.is_file() and managed(item.read_bytes()):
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


def generate(root, *, write=False, report=print):
    """Return 0 for current/success, 1 for drift and 2 for invalid input or I/O."""
    staged = {}
    try:
        outputs = render_outputs(root)
        obsolete = list(obsolete_outputs(root))
        changes = {}
        drift = bool(obsolete)
        for relative in obsolete:
            report(f"OBSOLETE {relative}")
        for relative, output in outputs.items():
            path = checked_path(root, relative)
            old = existing_bytes(path)
            report(f"INPUTS {relative}: {', '.join(output.dependencies) or '(fixed template)'}")
            if old == output.data:
                continue
            drift = True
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
    args = parser.parse_args(argv)
    return generate(args.root.absolute(), write=args.write)


if __name__ == "__main__":
    sys.exit(main())
