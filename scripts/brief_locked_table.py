"""List locked tests that name files or modules mentioned in a builder brief."""

import argparse
import ast
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
HEADING = "## Locked tests touching the changed files"
HEADER = ("locked test file", "names", "stays passing or replaced")
NO_HITS = "No locked tests touch the changed files."
PATH = r"[\w.-]+(?:/[\w.-]+)*"
INLINE_PATH = re.compile(r"(?<!`)\x60(?:\./)?(" + PATH + r")\x60(?!`)")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
SECTION = re.compile(r"^ {0,3}#{1,2}(?:[ \t]|$)")
LOCKED_SECTION = re.compile(r" {0,3}" + re.escape(HEADING) + r"[ \t]*")
REPLACEMENT = re.compile(r"replaced by (?:`(checks/proposed/[\w./-]+)`|(checks/proposed/[\w./-]+))")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid locked-test table arguments. Use --help.\n")


def brief_parts(brief):
    """Split the brief's prose from the generated section, ignoring fenced code."""
    prose, section = [], None
    in_section = False
    fence = ""
    for line in brief.splitlines():
        marker = FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = ""
        elif marker:
            fence = marker[1]
            if in_section:
                section.append("")
        elif LOCKED_SECTION.fullmatch(line):
            if section is None:
                section = []
            in_section = True
        elif SECTION.match(line):
            in_section = False
            prose.append(line)
        elif in_section:
            section.append(line)
        else:
            prose.append(line)
    return "\n".join(prose), section


def imported_modules(source):
    modules = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            modules.add(node.module)
            modules.update(f"{node.module}.{alias.name}" for alias in node.names)
    return modules


def locked_hits(root, prose):
    paths = sorted(
        {
            name
            for name in INLINE_PATH.findall(prose)
            if not {".", "..", ".env"}.intersection(name.split("/"))
            and (PurePosixPath(name).suffix or (root / name).is_file())
        }
    )
    basenames = {name: PurePosixPath(name).name for name in paths}
    mentions = {
        name: re.compile(r"(?<![\w.-])" + re.escape(basename) + r"(?![\w-]|\.[\w-])")
        for name, basename in basenames.items()
    }
    modules = {
        name: name.removesuffix("/__init__.py").removesuffix(".py").replace("/", ".")
        for name in paths
        if name.endswith(".py")
    }
    hits = {}
    root = root.resolve()
    locked = root / "checks/locked"
    if locked.resolve() != locked:
        raise ValueError("Locked test path is redirected.")
    tests = set(locked.rglob("test_*.py")) | set(locked.rglob("*_test.py"))
    for test in sorted(tests):
        name = test.relative_to(root).as_posix()
        try:
            target = test.resolve(strict=True)
        except (OSError, RuntimeError):
            hits[f"unreadable: {name}"] = ()
            continue
        if not target.is_relative_to(root) or any(
            part.lower().startswith(".env") for part in target.relative_to(root).parts
        ):
            hits[f"unreadable: {name}"] = ()
            continue
        if not paths or not target.is_file():
            continue
        source = target.read_text(encoding="utf-8-sig")
        imports = imported_modules(source) if modules else set()
        names = tuple(name for name in paths if mentions[name].search(source) or modules.get(name) in imports)
        if names:
            hits[name] = names
    return hits


def format_table(hits):
    if not hits:
        return NO_HITS
    lines = ["| " + " | ".join(HEADER) + " |", "|---|---|---|"]
    for test, names in hits.items():
        listed = ", ".join(f"`{name}`" for name in names)
        lines.append(f"| `{test}` | {listed} | |")
    return "\n".join(lines)


def cells(line):
    return tuple(cell.strip() for cell in line.strip().strip("|").split("|"))


def valid_disposition(value):
    if value == "stays passing":
        return True
    match = REPLACEMENT.fullmatch(value)
    if match is None:
        return False
    path = (match[1] or match[2]).split("/")
    return all(part not in ("", ".", "..") for part in path)


def validate_section(section, hits):
    if section is None:
        return False
    if not hits and NO_HITS in section:
        return True
    rows = iter(map(cells, section))
    for row in rows:
        if row == HEADER:
            break
    else:
        return False
    rule = next(rows, ())
    if len(rule) != 3 or not all(re.fullmatch(r":?-{3,}:?", cell) for cell in rule):
        return False
    covered = set()
    for row in rows:
        if len(row) != 3:
            break
        test, names, disposition = row
        test = test.strip("`")
        listed = {name.strip().strip("`") for name in names.split(",")} if names else set()
        if test in hits:
            if test in covered or listed != set(hits[test]) or not valid_disposition(disposition):
                return False
            covered.add(test)
    return covered == hits.keys()


def main(argv=None, *, root=ROOT):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("brief", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.brief.suffix != ".md" or args.brief.resolve().suffix != ".md":
            raise ValueError("Expected a Markdown brief.")
        prose, _ = brief_parts(args.brief.read_text(encoding="utf-8"))
        table = format_table(locked_hits(root, prose))
    except (OSError, ValueError, SyntaxError):
        print("Could not read the brief or locked tests.", file=sys.stderr)
        return 1
    print(table)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    raise SystemExit(main())
