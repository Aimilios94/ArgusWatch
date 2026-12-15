"""Refresh the read-only Obsidian clone and render its local dashboard."""

import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from graphlib import CycleError, TopologicalSorter
from html import escape
from pathlib import Path

# Direct execution from the vault must not create scripts/__pycache__.
previous_bytecode_setting = sys.dont_write_bytecode
sys.dont_write_bytecode = True
try:
    if __package__:
        from . import session_tasks as tasks
    else:
        import session_tasks as tasks
finally:
    sys.dont_write_bytecode = previous_bytecode_setting

VAULT = Path("C:/Vault/ArgusWatch")
MAIN = tasks.MAIN
USAGE = Path("runs/usage/latest.json")
OPENED_REVIEW_END = "2026-12-21"
LOG_LIMIT = 2000
BOOKMARK_PATH = Path(".obsidian/bookmarks.json")
EXCLUDE_PATH = Path(".git/info/exclude")
FAILURE = "vault update FAILED"
ALARM = re.compile(r"\| \d{4}-\d{2}-\d{2} \|.*\|")
BOOKMARKS = [
    "docs/STATUS.md",
    "_live/usage.md",
    "docs/learning/routing.md",
    "docs/USAGE.md",
    "docs/learning/process.md",
    "docs/learning/findings.md",
]
MODELS = {"claude": "Claude", "codex": "Codex"}
WINDOWS = {"five_hour": "5-hour", "seven_day": "weekly"}
RANK = {"green": 0, "amber": 1, "red": 2}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None


def write(path, text, *, vault=None, setup=False):
    """Write only a dashboard target, or one of the two setup targets."""
    vault = VAULT if vault is None else vault
    try:
        relative = path.relative_to(vault)
        allowed = relative in (Path("Roadmap.md"), Path("_me/opened.json")) or (
            len(relative.parts) > 1 and relative.parts[0] in ("_live", "Sessions")
        )
        if not allowed and not (setup and relative in (BOOKMARK_PATH, EXCLUDE_PATH)):
            raise tasks.Refused("Unsafe path.")
        tasks.plain(vault, path)
    except ValueError:
        raise tasks.Refused("Vault write refused.") from None
    data = text.encode("utf-8")
    if relative == BOOKMARK_PATH:
        if path.exists():
            return False
        try:
            tasks.atomic_write(path, data, exclusive=True)
        except FileExistsError:
            return False
    else:
        if path.exists() and path.read_bytes() == data:
            return False
        tasks.atomic_write(path, data)
    return True


def pull(vault):
    try:
        tasks.git(vault, "fetch", "github", timeout=120)
        target = tasks.git(vault, "rev-parse", "--verify", tasks.BASE)
        head = tasks.git(vault, "rev-parse", "--verify", "HEAD")
        if target != head:
            tasks.git(vault, "checkout", "--detach", tasks.BASE, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def window(entry, now):
    """(percent or None, reset text, colour). A passed reset makes the reading unknown."""
    entry = entry if isinstance(entry, dict) else {}
    used, resets = entry.get("used_percentage"), entry.get("resets_at")
    try:
        expired = datetime.fromisoformat(resets) <= now
    except (TypeError, ValueError):
        expired, resets = False, "unknown"
    if expired or isinstance(used, bool) or not isinstance(used, (int, float)) or not 0 <= used < float("inf"):
        return None, "unknown" if expired else resets, "amber"
    return used, resets, "green" if used < 70 else "amber" if used < 85 else "red"


def usage_table(data, now):
    data = data if isinstance(data, dict) else {}
    rows, tight, low = [], [], []
    for key, name in MODELS.items():
        section = data.get(key) if isinstance(data.get(key), dict) else {}
        worst = "green"
        for field, label in WINDOWS.items():
            used, resets, colour = window(section.get(field), now)
            worst = max(worst, colour, key=RANK.get)
            shown = "unknown" if used is None else f"{used:.0f}%"
            rows.append(f"| {name} | {label} | {shown} | {resets} | {colour} | {section.get('read_at', 'unknown')} |")
        if worst == "amber":
            tight.append(name)
        elif worst == "red":
            low.append(name)
    labels = ([f"tight: {', '.join(tight)}"] if tight else []) + ([f"low: {', '.join(low)}"] if low else [])
    return [
        f"**Mode:** {'; '.join(labels) or 'normal'}",
        "",
        "| Model | Window | Used | Resets (UTC) | Colour | Read (UTC) |",
        "|---|---|---|---|---|---|",
        *rows,
    ]


def usage_page(data, pulled, now):
    return "\n".join(
        [
            "# Usage now",
            "",
            *usage_table(data, now),
            "",
            "Mistral and paid credits are not in this file (screenshots only) and not part of the mode.",
            f"Page written {now:%Y-%m-%d %H:%M} UTC; vault update {'ok' if pulled else 'FAILED'}.",
            "",
        ]
    )


def note_opened(vault, now):
    if now.date().isoformat() > OPENED_REVIEW_END:
        return False
    workspace_path = vault / ".obsidian/workspace.json"
    tasks.plain(vault, workspace_path)
    # remove after the 21 Dec 2026 vault review
    workspace = read_json(workspace_path)
    recent = workspace.get("lastOpenFiles") if isinstance(workspace, dict) else None
    path = vault / "_me/opened.json"
    tasks.plain(vault, path)
    seen = read_json(path)
    if not isinstance(seen, dict) or not isinstance(seen.get("last_seen"), dict):
        seen = {"since": f"{now:%Y-%m-%d}", "last_seen": {}}
    for item in recent if isinstance(recent, list) else []:
        if item in BOOKMARKS:
            seen["last_seen"][item] = f"{now:%Y-%m-%d}"
    return write(path, json.dumps(seen, indent=2) + "\n", vault=vault)


def setup(vault):
    now = int(time.time() * 1000)
    items = [{"type": "file", "ctime": now, "path": name} for name in BOOKMARKS]
    bookmarks = write(vault / BOOKMARK_PATH, json.dumps({"items": items}, indent=2) + "\n", vault=vault, setup=True)
    path = vault / EXCLUDE_PATH
    tasks.plain(vault, path)
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    missing = [line for line in ("Sessions/", "Roadmap.md") if line not in old.splitlines()]
    if missing:
        excerpt = old + ("\n" if old and not old.endswith("\n") else "")
        write(path, excerpt + "\n".join(missing) + "\n", vault=vault, setup=True)
    return bookmarks


def markdown(text):
    return re.sub(r"([\\`*_{}\[\]$!~|])", r"\\\1", escape(text, quote=False))


def alarms(root):
    path = root / "docs/learning/alarms.md"
    tasks.plain(root, path)
    try:
        rows = [line for line in path.read_text(encoding="utf-8").splitlines() if ALARM.fullmatch(line)]
    except FileNotFoundError:
        return ["Alarms: unknown"]
    return [f"Alarms: {len(rows)}", *[f"- {markdown(line)}" for line in reversed(rows[-5:])]]


def session_page(data, automatic, alarm_lines, usage, now):
    lines = [f"# {markdown(data['session'])} · updated {now:%H:%M} UTC", ""]
    for task in data["tasks"]:
        checkbox = "x" if task["state"] == "done" else " "
        current = " **current**" if task["state"] == "current" else ""
        extra = " **⭐ extra**" if task["kind"] == "extra" else ""
        lines.append(f"- [{checkbox}] {markdown(task['text'])}{current}{extra}")
    waiting = list(dict.fromkeys([*data["waiting"], *automatic]))
    lines.extend(["", "## Waiting for owner", "", *[f"- {markdown(item)}" for item in waiting or ["None"]]])
    lines.extend(["", "## Alarms", "", *alarm_lines, "", "## Usage", "", *usage_table(usage, now), ""])
    return "\n".join(lines)


def closeout_page(date, data):
    lines = [f"# {date}"]
    for key in tasks.CLOSE_LISTS:
        lines.extend(["", f"## {key.replace('_', ' ').capitalize()}", ""])
        lines.extend(f"- {markdown(item)}" for item in data[key] or ["None"])
    lines.extend(
        [
            "",
            f"Next session: {markdown(data['next_session'])}",
            f"Owner minutes: {data['owner_minutes']}",
            f"What's next asks: {data['next_asks']}",
            "",
        ]
    )
    return "\n".join(lines)


def roadmap_nodes(data):
    if not isinstance(data, list):
        raise tasks.Refused("Invalid roadmap.")
    nodes = {}
    for node in data:
        if (
            not isinstance(node, dict)
            or not {"id", "label", "depends", "kind", "status"} <= node.keys()
            or node.keys() - {"id", "label", "depends", "kind", "status", "pr"}
            or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", tasks.line(node["id"]))
            or node["id"] in nodes
            or not isinstance(node["depends"], list)
            or any(not isinstance(dep, str) for dep in node["depends"])
            or node["kind"] not in tasks.KINDS
            or node["status"] not in tasks.STATES
            or ("pr" in node and not tasks.positive(node["pr"]))
        ):
            raise tasks.Refused("Invalid roadmap.")
        tasks.line(node["label"])
        nodes[node["id"]] = node
    if any(dep not in nodes for node in nodes.values() for dep in node["depends"]):
        raise tasks.Refused("Unknown roadmap dependency.")
    try:
        TopologicalSorter({key: node["depends"] for key, node in nodes.items()}).prepare()
    except CycleError:
        raise tasks.Refused("Roadmap dependency cycle.") from None
    return nodes


def mermaid_label(text):
    return re.sub(r'["#<>&`]', lambda match: f"#{ord(match[0])};", text)


def roadmap_page(data, merged):
    nodes = roadmap_nodes(data)
    done = {key for key, node in nodes.items() if node["status"] == "done" or node.get("pr") in merged}
    remaining = [key for key in nodes if key not in done]
    current = next((key for key in remaining if nodes[key]["status"] == "current"), None)
    if current is None:
        current = next((key for key in remaining if done.issuperset(nodes[key]["depends"])), None)
    lines = [
        "# Roadmap",
        "",
        "```mermaid",
        "flowchart TD",
        "  classDef done fill:#d1fae5,stroke:#047857,color:#111827",
        "  classDef current fill:#fef3c7,stroke:#b45309,color:#111827",
        "  classDef todo fill:#f3f4f6,stroke:#6b7280,color:#111827",
    ]
    for key, node in nodes.items():
        state = "done" if key in done else "current" if key == current else "todo"
        prefix = "⭐ extra " if node["kind"] == "extra" else ""
        lines.append(f'  n_{key}["{prefix}{mermaid_label(node["label"])}"]:::{state}')
    for key, node in nodes.items():
        lines.extend(f"  n_{dependency} --> n_{key}" for dependency in node["depends"])
    return "\n".join([*lines, "```", ""])


def render(vault, root, branch_root, usage_path, now):
    merged = tasks.merged_prs(vault)
    if merged is None:
        raise tasks.Refused("Merge history unavailable.")
    data, automatic = tasks.tick(root, branch_root, merged)
    closeout = tasks.latest_close(root)
    next_session = markdown(closeout[1]["next_session"]) if closeout else "not set"
    usage = read_json(usage_path)
    roadmap = tasks.saved_json(root, root / "docs/roadmap.json")
    pages = {
        "_live/Session.md": session_page(data, automatic, alarms(root), usage, now),
        "_live/Next.md": f"# Next session\n\n{next_session}\n",
        "_live/usage.md": usage_page(usage, True, now),
        "Roadmap.md": roadmap_page(roadmap, merged),
    }
    if closeout:
        date, record = closeout
        pages[f"Sessions/{date}.md"] = closeout_page(date, record)
    return pages


def mark_failed(vault, name, fallback):
    path = vault / "_live" / name
    tasks.plain(vault, path)
    old = path.read_text(encoding="utf-8") if path.exists() else fallback
    if old.endswith(FAILURE + ".\n"):
        return False
    if name == "usage.md" and old.endswith("vault update ok.\n"):
        text = old.removesuffix("vault update ok.\n") + FAILURE + ".\n"
    else:
        text = f"{old.rstrip()}\n\n{FAILURE}.\n"
    return write(path, text, vault=vault)


def log_update(root, now, ok, seconds, changed):
    path = root / "runs/vault/updates.jsonl"
    tasks.plain(root, path)
    rows = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    largest = 0.0
    if rows:
        try:
            last = json.loads(rows[-1])
            gap = (now - datetime.fromisoformat(last["at"])).total_seconds() / 60
            largest = round(max(last["largest_gap_minutes"], gap, 0), 3)
        except (ValueError, KeyError, TypeError):
            pass
    rows.append(
        json.dumps(
            {
                "at": now.isoformat(),
                "ok": ok,
                "seconds": round(seconds, 3),
                "changed": changed,
                "largest_gap_minutes": largest,
            }
        )
    )
    tasks.atomic_write(path, ("\n".join(rows[-LOG_LIMIT:]) + "\n").encode("utf-8"))


def main(argv=None):
    parser = tasks.Parser(description=__doc__)
    parser.add_argument("--vault", type=Path, default=VAULT)
    parser.add_argument("--main-root", type=Path, default=MAIN)
    parser.add_argument("--branch-root", type=Path)
    parser.add_argument("--usage-file", type=Path)
    parser.add_argument("--setup", action="store_true")
    args = parser.parse_args(argv)
    vault, root = args.vault, args.main_root
    branch_root = args.branch_root or (tasks.BRANCH_ROOT if root == MAIN else root)
    usage_path = args.usage_file or root / USAGE
    now, start = datetime.now(UTC), time.monotonic()
    try:
        if root.resolve().is_relative_to(vault.resolve()) or usage_path.resolve().is_relative_to(vault.resolve()):
            raise tasks.Refused("Unsafe path.")
    except (OSError, ValueError):
        print(FAILURE, file=sys.stderr)
        return 1
    changed = False
    ok = pull(vault)
    if ok:
        try:
            pages = render(vault, root, branch_root, usage_path, now)
            # Refuse unsafe targets before replacing any dashboard page.
            for name in pages:
                tasks.plain(vault, vault / name)
            for name, body in pages.items():
                changed |= write(vault / name, body, vault=vault)
            note_opened(vault, now)
            if args.setup:
                setup(vault)
        except (OSError, ValueError):
            ok = False
    if not ok:
        for name, fallback in (
            ("usage.md", usage_page(read_json(usage_path), False, now)),
            ("Session.md", f"# Session · updated {now:%H:%M} UTC\n"),
        ):
            try:
                changed |= mark_failed(vault, name, fallback)
            except (OSError, ValueError):
                pass
    try:
        with tasks.runs_lock(root, "vault"):
            log_update(root, now, ok, time.monotonic() - start, changed)
    except (OSError, ValueError):
        ok = False
    if not ok:
        print(FAILURE, file=sys.stderr)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
