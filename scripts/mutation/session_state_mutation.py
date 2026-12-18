"""Rerun the session-state mutation campaign with /opt/checks.

Tracked copy of the round 2 script (seed 20261218, 295 mutants at 79cca53). To run it, copy it to
`runs/session-round2/mutation.py` in the Codex clone: it finds the repo root two folders up. The proposed
locked-hits tests and the launcher sites belong to `feat/locked-test-check`, so they are gone from
`feat/session-state`.

From the repo root, run:
    /opt/checks/bin/python runs/session-round2/mutation.py before
Use --ids to rerun survivors and --historical for the untouched original sites.
Each mutant is applied in a temporary checkout outside the repository.
"""

import argparse
import ast
import concurrent.futures
import difflib
import io
import json
import os
import random
import re
import shutil
import subprocess
import tarfile
import tempfile
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
START = "1b1485a098f86071a2e52353ec7f7f1b1c165655"
SEED = 20261218
LAUNCHER = [
    "checks/locked/step5/test_task_launcher.py",
    "checks/locked/step5/test_task_worker.py",
    "checks/locked/launcher",
]
DASHBOARD = ["checks/locked/vault"]
ROADMAP = ["checks/locked/gate/test_roadmap_format.py"]
GATE = ["checks/locked/gate/test_gate_docs_and_reuse.py"]
DOCUMENTATION = ["checks/locked/shared_core/test_generation.py"]
LOCKED = {
    "session_state": DASHBOARD,
    "locked_hits": LAUNCHER,
    "launch_task": LAUNCHER,
    "session_tasks": DASHBOARD + ROADMAP + GATE,
    "vault_sync": DASHBOARD + ROADMAP,
    "docs": DOCUMENTATION,
}
PROPOSED = "checks/locked/session_state"
TEST = [
    "timeout",
    "60",
    "/opt/checks/bin/python",
    "-m",
    "pytest",
    "-q",
    "--tb=short",
    "-k",
    # Host-hook test: needs .claude/hooks, which the temporary tree does not have; it covers the lock helper,
    # not session state, so no mutant here depends on it. Review 2026-12-24: run it once on the unmutated tree.
    "not test_lock_commit_runs_full_gate_even_with_passing_parent_receipt",
    "-p",
    "no:cacheprovider",
]
ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1"}
MUTANTS = []


def add(module, identifier, old, new, occurrence=1):
    MUTANTS.append((module, identifier, old, new, occurrence))


def cases(module, choices):
    for choice in choices:
        add(module, *choice)


cases(
    "session_state",
    [
        ("S01", "current.json", "state.json"),
        ("S02", "relays.json", "counts.json"),
        ("S03", '("ok", "blocked-missing", "blocked-stale")', '("ok", "blocked-missing", "blocked-stale", "blocked")'),
        ("S04", '("working", "waiting", "idle", "closed")', '("working", "waiting", "idle", "closed", "paused")'),
        ("S05", '("claude", "codex")', '("claude", "codex", "other")'),
        ("S06", "return str(UUID(tasks.line(value)))", "return tasks.line(value)"),
        ("S07", "return str(UUID(tasks.line(value)))", "return str(UUID(tasks.line(value))).upper()"),
        ("S08", "if not TIMESTAMP.fullmatch(tasks.line(value)):", "if False:"),
        ("S09", "(?:\\.[0-9]+)?Z", "(?:\\.[0-9]{1,6})?Z"),
        ("S10", "return datetime.fromisoformat(value)", "return value"),
        ("S11", "    tasks.plain(root, path)", "    pass"),
        ("S12", "        return MISSING", "        return None"),
        (
            "S13",
            "        not isinstance(data, dict)\n        or data.keys() != FIELDS",
            "        data.keys() != FIELDS",
        ),
        ("S14", "or data.keys() != FIELDS", "or not FIELDS <= data.keys()"),
        ("S15", "or data.keys() != FIELDS", "or not data.keys() <= FIELDS"),
        ("S16", 'or data["surface"] not in SURFACES', "or False"),
        ("S17", 'or data["state"] not in STATES', "or False"),
        ("S18", '    session_id(data["session_id"])\n', ""),
        ("S19", '    tasks.line(data["model"])\n', ""),
        ("S20", '    tasks.line(data["effort"])\n', ""),
        ("S21", '    timestamp(data["updated_at"])\n', ""),
        ("S22", '        timestamp(data["idle_since"])\n', "        pass\n"),
        ("S23", 'elif data["idle_since"] is not None:', "elif False:"),
        ("S24", "if not isinstance(records, list):", "if False:"),
        ("S25", "not isinstance(record, dict) or record.keys()", "record.keys()"),
        ("S26", ' or record.keys() != {"utc", "result"}', ""),
        ("S27", ' or record["result"] not in RELAY_RESULTS', ""),
        ("S28", '        timestamp(record["utc"])\n', ""),
        ("S29", '.replace("+00:00", "Z")', ""),
        ("S30", '(data.get("idle_since") or now) if state == "idle"', 'now if state == "idle"'),
        ("S31", 'if state == "idle" else None', 'if state == "idle" else data.get("idle_since")'),
        ("S32", '"updated_at": now', '"updated_at": data.get("updated_at", now)'),
        (
            "S33",
            "        if data is not None:\n            write_state(root, data, state)",
            "        write_state(root, data or {}, state)",
        ),
        ("S34", "except (OSError, ValueError):\n        pass", "except ValueError:\n        pass"),
        ("S35", 'with tasks.runs_lock(root, "session"):', 'with tasks.runs_lock(root, "state"):'),
        (
            "S36",
            'args.effort if args.effort is not None else os.environ.get("CLAUDE_EFFORT")',
            'os.environ.get("CLAUDE_EFFORT") or args.effort',
        ),
        ("S37", '"model": tasks.line(args.model)', '"model": args.model'),
        (
            "S38",
            'data is None or session_id(data["session_id"]) != identity',
            'data is None or data["session_id"] != identity',
        ),
        ("S39", ' or session_id(data["session_id"]) != identity', ""),
        ("S40", 'with tasks.runs_lock(root, "session"):', 'with tasks.runs_lock(root, "relays"):', 2),
        ("S41", "                records = read_relays(root)", "                records = []"),
        ("S42", '"total": len(records)', '"total": len(records) - counts["ok"]'),
        ("S43", '"blocked-missing": counts["blocked-missing"]', '"blocked-missing": counts["blocked-stale"]'),
        (
            "S44",
            "    except (OSError, ValueError):\n        print(RELAY_UNAVAILABLE)",
            "    except ValueError:\n        print(RELAY_UNAVAILABLE)",
        ),
        (
            "S45",
            "    except (OSError, ValueError):\n        print(UNAVAILABLE)",
            "    except ValueError:\n        print(UNAVAILABLE)",
        ),
        ("S46", 'start.add_argument("--model", required=True)', 'start.add_argument("--model")'),
        (
            "S47",
            '            if args.command == "check":\n                matching_session(root, identity)',
            '            if args.command == "check":\n                pass',
        ),
        ("S48", "    sys.exit(main())", "    main()"),
        ("S49", "    import session_tasks as tasks", "    from . import session_tasks as tasks"),
        ("S50", "args.session_id if args.session_id is not None", "args.session_id if args.session_id"),
        ("S51", "args.effort if args.effort is not None", "args.effort if args.effort"),
        ("S52", "allow_abbrev=False", "allow_abbrev=True", 2),
    ],
)

cases(
    "locked_hits",
    [
        ("H01", "(?<!`)", ""),
        ("H02", "(?!`)", ""),
        ("H03", r"[^\x60\r\n]+".replace(r"\x60", "`"), r"[^`]+"),
        ("H04", "match[2].strip()", "match[2]"),
        ("H05", '"/" in name or ', ""),
        ("H06", "or name.endswith(PATH_SUFFIXES) ", ""),
        ("H07", " or len(name.split()) >= 2", ""),
        ("H08", "len(name.split()) >= 2", "len(name.split()) == 2"),
        ("H09", "lstat()", "stat()"),
        ("H10", " and not session_host.is_reparse_point(info)", ""),
        ("H11", "    raise error", "    return None"),
        ("H12", "    if not names:\n        return []\n", ""),
        ("H13", 'locked = checks / "locked"', 'locked = checks / "proposed"'),
        ("H14", "not plain_directory(checks) or not plain_directory(locked)", "not plain_directory(locked)"),
        ("H15", " or not plain_directory(locked)", ""),
        ("H16", "    except FileNotFoundError:\n        return []", "    except OSError:\n        return []"),
        ("H17", "onerror=raise_error", "onerror=None"),
        ("H18", "children[:] = [name for name in children if plain_directory(folder / name)]", "children[:] = []"),
        ("H19", "children[:] = [name for name in children if plain_directory(folder / name)]", "pass"),
        ("H20", 'path.suffix != ".py" or ', ""),
        ("H21", " or not task_state.regular(path.lstat())", ""),
        ("H22", 'errors="replace", newline=None', 'errors="strict", newline=None'),
        ("H23", "enumerate(stream, 1)", "enumerate(stream)"),
        ("H24", "if name in line", "if name.casefold() in line.casefold()"),
        ("H25", "return sorted(hits)", "return sorted(hits, reverse=True)"),
        ("H26", 'sha256("\\n".join(hits)', 'sha256("".join(hits)'),
        ("H27", ".hexdigest()[:12]", ".hexdigest()[:11]"),
        ("H28", "if code != expected:", "if code is None:"),
        ("H29", "hits[:30]", "hits[:31]"),
        ("H30", "hits[:30]", "hits[:29]"),
        ("H31", "char if char.isprintable() else ascii(char)[1:-1]", "char"),
        ("H32", "code is not None", "bool(code)"),
        ("H33", "    import session_checks\n", "    from . import session_checks\n"),
    ],
)

cases(
    "launch_task",
    [
        (
            "L01",
            "    from . import build_prompt, github_base, locked_hits, session_checks, session_host, task_state, tree_run",
            "    from . import build_prompt, github_base, session_checks, session_host, task_state, tree_run",
        ),
        ("L02", "    import locked_hits\n", ""),
        ("L03", 'parser.add_argument("--locked-hits-ok"', 'parser.add_argument("--locked-hits-code"'),
        (
            "L04",
            'parser.add_argument("--locked-hits-ok", help=',
            'parser.add_argument("--locked-hits-ok", required=True, help=',
        ),
        ("L05", "            args.resume\n            and previous", "            True\n            and previous"),
        (
            "L06",
            '            and previous is not None\n            and previous.data.get("locked_hit_count", 0) > 0',
            '            and previous.data.get("locked_hit_count", 0) > 0',
        ),
        ("L07", 'previous.data.get("locked_hit_count", 0) > 0', 'previous.data.get("locked_hit_count", 0) >= 0'),
        ("L08", 'previous.data.get("locked_hit_count", 0) > 0', 'previous.data.get("locked_hit_count", 0) > 1'),
        ("L09", '            and previous.data.get("locked_hits_code_given") is True\n', ""),
        (
            "L10",
            'previous.data.get("locked_hits_code_given") is True',
            'bool(previous.data.get("locked_hits_code_given"))',
        ),
        ("L11", "            and args.locked_hits_ok is None\n", ""),
        (
            "L12",
            "locked_review = {} if already_confirmed else locked_hits.confirm(clone, brief, args.locked_hits_ok)",
            "locked_review = {}",
        ),
        (
            "L13",
            "{} if already_confirmed else locked_hits.confirm(clone, brief, args.locked_hits_ok)",
            "locked_hits.confirm(clone, brief, args.locked_hits_ok)",
        ),
        ("L14", "                    **locked_review,\n", ""),
        (
            "L15",
            "        if args.resume and locked_review:\n            record.update(**locked_review)",
            "        pass",
        ),
        ("L16", "        if args.resume and locked_review:", "        if locked_review:"),
        ("L17", "        if args.resume and locked_review:", "        if args.resume:"),
        ("L18", "locked_hits.confirm(clone, brief, args.locked_hits_ok)", "locked_hits.confirm(clone, brief, None)"),
    ],
)

cases(
    "session_tasks",
    [
        (
            "T01",
            '{"wait": "waiting", "clear": "working", "close": "closed"}',
            '{"clear": "working", "close": "closed"}',
        ),
        ("T02", '"wait": "waiting"', '"wait": "idle"'),
        ("T03", '"clear": "working"', '"clear": "waiting"'),
        ("T04", '"close": "closed"', '"close": "idle"'),
        (
            "T05",
            '{"wait": "waiting", "clear": "working", "close": "closed"}',
            '{"wait": "waiting", "clear": "working", "close": "closed", "start": "working"}',
        ),
        ("T06", "if args.command in CURRENT_STATES:", "if True:"),
        (
            "T07",
            "                        from session_state import update_if_present",
            "                        from .session_state import update_if_present",
        ),
        (
            "T08",
            "                    update_if_present(root, CURRENT_STATES[args.command])",
            '                    update_if_present(root, "working")',
        ),
    ],
)

cases(
    "vault_sync",
    [
        ("V01", "        from . import session_state\n", ""),
        ("V02", "        import session_state\n", ""),
        ("V03", "data = session_state.read_current(root)", "data = None"),
        (
            "V04",
            '    except (OSError, ValueError):\n        return "Session state: unknown"',
            '    except ValueError:\n        return "Session state: unknown"',
        ),
        (
            "V05",
            '    except (OSError, ValueError):\n        return "Session state: unknown"',
            '    except OSError:\n        return "Session state: unknown"',
        ),
        ("V06", 'return "Session state: unknown"', "return None"),
        (
            "V07",
            "    if data is None:\n        return None\n    values",
            '    if data is None:\n        return "Session state: unknown"\n    values',
        ),
        ("V08", 'data["session_id"][:8]', 'data["session_id"]'),
        ("V09", '("surface", "model", "effort", "state")', '("surface", "state", "effort", "model")'),
        ("V10", '" · ".join(markdown(value) for value in values)', '" · ".join(values)'),
        (
            "V11",
            "def session_page(data, automatic, alarm_lines, usage, now, current=None):",
            "def session_page(data, automatic, alarm_lines, usage, now, current):",
        ),
        (
            "V12",
            "    if current is not None:\n        lines.append(current)",
            "    if current:\n        lines.append(current)",
        ),
        ("V13", "        lines.append(current)", "        lines.insert(0, current)"),
        ("V14", '    lines.append("")\n    for task', "    for task"),
        ("V15", "now, session_state_line(root))", "now)"),
        ("V16", "now, session_state_line(root))", "now, session_state_line(vault))"),
        ("V17", 'return "Session state: " + ', 'return "Session: " + '),
    ],
)


# The old anchors still run literally in --historical. Map changed anchors to
# the corresponding operation for the current source, including restored
# bypasses for checks which round 2 made fail-closed.
UPDATED_ANCHORS = {
    "S42": ('"total": sum(counts.values())', '"total": sum(counts.values()) - counts["ok"]'),
    "H06": ("name.endswith(PATH_SUFFIXES) or ", ""),
    "H07": ("if not any(path_tokens(name)) and len(name.split()) >= 2:", "if False:"),
    "H16": (
        "except FileNotFoundError:\n        raise task_state.Refused(SCAN_INCOMPLETE) from None",
        "except OSError:\n        return []",
    ),
    "H18": (
        "if any(not plain_directory(folder / name) for name in children):\n            raise task_state.Refused(SCAN_INCOMPLETE)",
        "children[:] = []",
    ),
    "H19": ("if any(not plain_directory(folder / name) for name in children):", "if False:"),
    "H20": ('if path.suffix != ".py":', "if False:"),
    "H21": (
        "body = task_state.read_regular(path, path.lstat().st_size, unsafe=SCAN_INCOMPLETE)",
        "body = path.read_bytes()",
    ),
    "H22": ('errors="replace"), newline=None', 'errors="strict"), newline=None'),
    "L12": (
        "locked_review = locked_hits.confirm(clone, brief, args.locked_hits_ok, already_confirmed=already_confirmed)",
        "locked_review = {}",
    ),
    "L13": ("already_confirmed=already_confirmed)", "already_confirmed=False)"),
    "L18": ("confirm(clone, brief, args.locked_hits_ok,", "confirm(clone, brief, None,"),
    "T01": ('{"wait": "waiting", "clear": "working"}', '{"clear": "working"}'),
    "T04": ('session_state.write_state(root, builder, "closed")', 'session_state.write_state(root, builder, "idle")'),
    "T05": ('{"wait": "waiting", "clear": "working"}', '{"wait": "waiting", "clear": "working", "start": "working"}'),
}
DOC_COMMANDS = {
    "start-session": [
        "scripts/session_tasks.py now N",
        "scripts/session_tasks.py done N",
        'scripts/session_tasks.py wait "text"',
        "scripts/session_tasks.py clear",
    ],
    "end-session": [
        "check --session-id <this-session-uuid>",
        "close --file runs/session/close-input.json --session-id <this-session-uuid>",
        "scripts/session_state.py relays --session",
    ],
}
SUPPLEMENT = [
    ("locked_hits", "import io\n", ""),
    ("locked_hits", "def path_tokens(text):", "def file_tokens(text):"),
    ("locked_hits", "TOKEN.findall(text)", "TOKEN.findall('')"),
    ("locked_hits", "names = set(path_tokens(brief))", "names = set()"),
    ("locked_hits", "for match in BACKTICKS.finditer(brief):", "for match in BACKTICKS.finditer(''):"),
    ("locked_hits", "display_hit(hit):", "display_hit(*, hit):"),
    ("locked_hits", "already_confirmed=False):", "already_confirmed=True):"),
    ("locked_hits", "hits = find(clone, brief_names(brief))", "hits = []"),
    ("session_state", "class CurrentUnavailable(ValueError):", "class CurrentFailure(ValueError):"),
    ("session_state", "for counts in records.values():", "for counts in ():"),
    ("session_state", "def relay_counts(records):", "def relay_counts(*, records):"),
    ("session_state", "def roll_up(records, *, reset=False):", "def roll_up(records, *, reset=True):"),
    (
        "session_state",
        "    counts = relay_counts(records)\n    previous",
        "    counts = dict.fromkeys(RELAY_RESULTS, 0)\n    previous",
    ),
    (
        "session_state",
        "previous = {result: previous[result] + count for result, count in counts.items()}",
        "previous = counts.copy()",
    ),
    ("session_state", "counts = dict.fromkeys(RELAY_RESULTS, 0)", "counts = dict.fromkeys(RELAY_RESULTS, 1)"),
    (
        "session_state",
        "            records = read_relays(root)\n            write_state",
        "            records = []\n            write_state",
    ),
    ("session_state", "def closeout_session(root, value):", "def closeout_session(root, *, value):"),
    (
        "session_state",
        "        data = read_current(root)\n    except (OSError, ValueError):\n        if value",
        "        data = None\n    except (OSError, ValueError):\n        if value",
    ),
    (
        "session_state",
        "        return None  # The legacy dashboard can close without a registered builder.",
        "        raise tasks.Refused(CLOSE_REFUSED) from None",
    ),
    (
        "session_state",
        "        raise tasks.Refused(CLOSE_REFUSED)\n    return None",
        "        raise tasks.Refused(CLOSE_REFUSED)\n    return {}",
    ),
    ("session_state", "                path = root / RELAYS", "                path = root / CURRENT"),
    (
        "session_state",
        "            counts = relay_counts(records)\n            if not args.session",
        "            counts = dict.fromkeys(RELAY_RESULTS, 0)\n            if not args.session",
    ),
    ("session_tasks", "class FileTooLarge(Refused):", "class FileTooLarge(ValueError):"),
    ("session_tasks", "            from . import session_state\n", "            pass\n"),
    ("session_tasks", "            import session_state\n", "            pass\n"),
    ("session_tasks", "builder = session_state.closeout_session(root, args.session_id)", "builder = None"),
]


def git(*args):
    return subprocess.check_output(["git", "-C", str(REPO), *args])


def snapshot(destination, historical):
    archive = git("archive", START)
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        allowed = [entry for entry in bundle if not set(Path(entry.name).parts) & {".env", ".claude", ".vibe"}]
        bundle.extractall(destination, members=allowed, filter="data")
    proposed = Path(PROPOSED)
    scratch_proposed = destination / "checks/proposed/session_state"
    if not historical:
        changed = git("diff", "--name-only", "-z", START).decode().split("\0")
        for entry in filter(None, changed):
            relative = Path(entry)
            if set(relative.parts) & {".env", ".claude", ".vibe"} or relative.is_relative_to("checks/locked"):
                raise ValueError(f"Unexpected tracked change in mutation inputs: {relative}")
            shutil.copyfile(REPO / relative, destination / relative)
        for test in (REPO / scratch_proposed.relative_to(destination)).glob("test_*.py"):
            if not (scratch_proposed / test.name).exists():
                shutil.copyfile(test, scratch_proposed / test.name)
    scratch_proposed.rename(destination / proposed)


def replace(source, old, new, occurrence):
    match = list(re.finditer(re.escape(old), source))[occurrence - 1]
    return source[: match.start()] + new + source[match.end() :], source.count("\n", 0, match.start()) + 1


def old_sites(tree, historical):
    for module, identifier, old, new, occurrence in MUTANTS:
        relative = Path("scripts") / f"{module}.py"
        if not historical and identifier in UPDATED_ANCHORS:
            old, new = UPDATED_ANCHORS[identifier]
            occurrence = 1
        source = (tree / relative).read_bytes().decode()
        mutant, line = replace(source, old, new, occurrence)
        ast.parse(mutant)
        yield module, identifier, relative, line, mutant, old, new


def changed_lines(original, source):
    matcher = difflib.SequenceMatcher(a=original.splitlines(), b=source.splitlines(), autojunk=False)
    return {
        line
        for tag, _, _, start, end in matcher.get_opcodes()
        if tag in {"insert", "replace"}
        for line in range(start + 1, end + 1)
    }


def alternatives(node):
    if isinstance(node, (ast.If, ast.IfExp)):
        yield node.test, "False"
        yield node.test, "True"
    elif isinstance(node, ast.Compare) and len(node.ops) == 1:
        yield node, f"not ({ast.unparse(node)})"
    elif isinstance(node, ast.BoolOp):
        for index in range(len(node.values)):
            yield (
                node,
                (" or " if isinstance(node.op, ast.Or) else " and ").join(
                    f"({ast.unparse(value)})" for j, value in enumerate(node.values) if j != index
                ),
            )
    elif isinstance(node, ast.Try):
        for handler in node.handlers:
            if handler.type is not None:
                yield handler.type, "TypeError"
    elif isinstance(node, ast.Return) and node.value is not None:
        yield node.value, "None"
    elif isinstance(node, (ast.Raise, ast.Expr)):
        if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)):
            yield node, "pass"
    elif isinstance(node, ast.keyword):
        if isinstance(node.value, ast.Constant):
            yield node.value, repr(not node.value.value) if type(node.value.value) is bool else "None"
    elif isinstance(node, ast.Constant) and type(node.value) is str and node.value:
        yield node, repr(node.value + "_")
    elif isinstance(node, ast.AugAssign):
        yield node.value, "0"
    elif isinstance(node, ast.Call) and node.args and isinstance(node.func, ast.Attribute) and node.func.attr == "save":
        yield node.args[-1], "{}"


def replace_node(source, lines, node, replacement):
    # AST offsets are UTF-8 bytes within a line.
    body = source.encode()
    start = sum(map(len, lines[: node.lineno - 1])) + node.col_offset
    end = sum(map(len, lines[: node.end_lineno - 1])) + node.end_col_offset
    return (body[:start] + replacement.encode() + body[end:]).decode(), body[start:end].decode()


def new_sites(tree, originals):
    candidates = []
    rng = random.Random(SEED)
    for module in ("locked_hits", "launch_task", "session_state", "session_tasks"):
        relative = Path("scripts") / f"{module}.py"
        source = (tree / relative).read_bytes().decode()
        original = git("show", f"{START}:{relative.as_posix()}").decode()
        lines = source.encode().splitlines(keepends=True)
        changed = changed_lines(original, source)
        syntax = ast.parse(source)
        used = {variant[4] for variant in originals if variant[2] == relative}
        sites = {}
        for expression in ast.walk(syntax):
            for node, replacement in alternatives(expression):
                if node.lineno not in changed:
                    continue
                mutant, old = replace_node(source, lines, node, replacement)
                if mutant == source or mutant in used:
                    continue
                try:
                    ast.parse(mutant)
                except SyntaxError:
                    continue
                used.add(mutant)
                sites.setdefault(node.lineno, []).append((module, relative, node.lineno, mutant, old, replacement))
        # Prefer changed behavior on each executable line, then add a second
        # operation on lines with multiple applicable points, in seeded order.
        for line in sorted(sites):
            candidates.append(sites[line][0])
        remaining = [entry for entries in sites.values() for entry in entries[1:]]
        rng.shuffle(remaining)
        candidates.extend(remaining[: max(12, len(sites) // 2)])
        print(f"{module}: {len(sites)} changed executable lines with mutation candidates", flush=True)

    for folder in ("shared_core/commands", "docs/generated/claude/commands"):
        for command, references in DOC_COMMANDS.items():
            relative = Path(folder) / f"{command}.md"
            source = (tree / relative).read_bytes().decode()
            for old in references:
                new = (
                    old.replace("session_tasks.py", "session_state.py")
                    if command == "start-session"
                    else old.split(" --session")[0]
                )
                mutant, line = replace(source, old, new, 1)
                candidates.append(("docs", relative, line, mutant, old, new))
    for index, (module, relative, line, mutant, old, new) in enumerate(candidates, 1):
        yield module, f"R{index:03d}", relative, line, mutant, old, new


def supplemental_sites(tree):
    for index, (module, old, new) in enumerate(SUPPLEMENT, 1):
        relative = Path("scripts") / f"{module}.py"
        source = (tree / relative).read_bytes().decode()
        mutant, line = replace(source, old, new, 1)
        ast.parse(mutant)
        yield module, f"X{index:02d}", relative, line, mutant, old, new
    for index, command in enumerate(DOC_COMMANDS, len(SUPPLEMENT) + 1):
        relative = Path("docs/generated/claude/commands") / f"{command}.md"
        source = (tree / relative).read_bytes().decode()
        old = re.search(r"sha256=[a-f0-9]{64}", source)[0]
        new = "sha256=" + "0" * 64
        mutant, line = replace(source, old, new, 1)
        yield "docs", f"X{index:02d}", relative, line, mutant, old, new


PER_MUTANT_TIMEOUT = 900
ZOMBIE_LIMIT = 500


def zombies():
    """Count zombie processes in this container (Linux only; 0 elsewhere)."""
    count = 0
    for status in Path("/proc").glob("[0-9]*/status"):
        try:
            if "State:\tZ" in status.read_text(errors="replace"):
                count += 1
        except OSError:
            continue
    return count


def run_group(command, cwd):
    """Run one test command in its own process group; always kill the whole group, with a timeout."""
    count = zombies()
    if count > ZOMBIE_LIMIT:
        raise SystemExit(
            f"Stopping: {count} zombie processes in the container (limit {ZOMBIE_LIMIT}). "
            "The container's PID 1 does not reap them; restart it (or add init: true) and rerun."
        )
    process = subprocess.Popen(
        command, cwd=cwd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True
    )
    try:
        output, _ = process.communicate(timeout=PER_MUTANT_TIMEOUT)
        code = process.returncode
    except subprocess.TimeoutExpired:
        code = 124
        output = b"timeout\n"
    finally:
        try:
            os.killpg(process.pid, 9)
        except (ProcessLookupError, PermissionError):
            pass
        process.wait()
    return types.SimpleNamespace(stdout=output, returncode=code)


def run_tests(tree, targets, log):
    remaining = [target for target in targets if target not in GATE]
    groups = [[PROPOSED, *remaining]]
    if any(target in GATE for target in targets):
        groups.append(GATE)
    codes = []
    with log.open("wb") as stream:
        for index, paths in enumerate(groups):
            result = run_group([*TEST, *paths, "--basetemp", str(tree / f"test-tmp-{index}")], tree)
            stream.write(result.stdout)
            codes.append(result.returncode)
    incomplete = next((code for code in codes if code not in (0, 1)), None)
    if incomplete is not None:
        return {2: "collection/interrupted", 124: "timeout"}.get(incomplete, f"runner error ({incomplete})")
    if 1 in codes:
        return "killed"
    return "survived"


def execute(tree, variant, logs):
    module, identifier, relative, line, mutant, old, new = variant
    with tempfile.TemporaryDirectory(dir=tree.parent, prefix=f"{identifier}-") as path:
        scratch = Path(path) / "tree"
        shutil.copytree(tree, scratch)
        (scratch / relative).write_bytes(mutant.encode())
        status = run_tests(scratch, LOCKED[module], logs / f"{identifier}.log")
    return {
        "id": identifier,
        "module": module,
        "file": relative.as_posix(),
        "line": line,
        "status": status,
        "old": old,
        "new": new,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("round")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--baseline", action="store_true")
    parser.add_argument("--historical", action="store_true")
    parser.add_argument(
        "--tests-from", type=Path, help="Override the proposed tests with a prior locked-layout snapshot."
    )
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()
    logs = HERE / args.round
    logs.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="session-round2-mutations-") as path:
        tree = Path(path) / "base"
        tree.mkdir()
        snapshot(tree, args.historical)
        if args.tests_from is not None:
            tests = sorted(args.tests_from.glob("test_*.py"))
            if not tests:
                parser.error("--tests-from must contain test files.")
            for test in tests:
                shutil.copyfile(test, tree / PROPOSED / test.name)
        if args.baseline:
            targets = sorted({test for group in LOCKED.values() for test in group})
            status = run_tests(tree, targets, logs / "baseline.log")
            print(status)
            return int(status != "survived")
        original = list(old_sites(tree, args.historical))
        variants = (
            original if args.historical else original + list(new_sites(tree, original)) + list(supplemental_sites(tree))
        )
        rng = random.Random(SEED)
        rng.shuffle(variants)
        if args.ids:
            variants = [item for item in variants if item[1] in args.ids]
            if len(variants) != len(set(args.ids)):
                parser.error("Unknown mutation ID.")
        print(f"{len(variants)} mutants, seed {SEED}", flush=True)
        if args.list:
            for module, identifier, relative, line, _, old, new in sorted(variants, key=lambda variant: variant[1]):
                print(identifier, module, f"{relative}:{line}", repr(old), "=>", repr(new))
            return 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            running = [pool.submit(execute, tree, variant, logs) for variant in variants]
            with (logs / "results.jsonl").open("w", encoding="utf-8", newline="\n") as out:
                for future in concurrent.futures.as_completed(running):
                    result = future.result()
                    print(result["id"], result["status"], flush=True)
                    print(json.dumps(result), file=out, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
