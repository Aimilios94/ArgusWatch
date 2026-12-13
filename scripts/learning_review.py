"""Retire approved learning text and prepare Dot's fourth-review inventory."""

import argparse
import json
import re
from collections import defaultdict
from datetime import UTC, date, datetime
from pathlib import Path, PurePosixPath

if __package__:
    from .harvest_signals import read, within_run
    from .shared_core import checked_path
else:
    from harvest_signals import read, within_run

    from shared_core import checked_path

ARCHIVE = "docs/learning/retired.md"
ARCHIVE_HEADER = "# Retired learning\n\nApproved retirements. Original text is kept as historical data.\n\n"


def valid_date(value):
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def retire(root, *, source, anchor, start, end, reason, approval, today, superseded="", write=True):
    path = PurePosixPath(source)
    if (
        source == ARCHIVE
        or source != "docs/LESSONS.md"
        and (not source.startswith("docs/learning/") or path.suffix != ".md")
        or not valid_date(today)
        or not all(value.strip() and value.isprintable() and "|" not in value for value in (reason, anchor))
        or not re.fullmatch(r"A-[\w-]+", approval, re.ASCII)
        or (superseded and not re.fullmatch(r"[\w./-]+", superseded, re.ASCII))
    ):
        raise ValueError("Invalid retirement input.")
    active = checked_path(root, source)
    archive = checked_path(root, ARCHIVE)
    approvals = checked_path(root, "docs/learning/approvals.md")
    approved = False
    for line in read(approvals).splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) == 5 and f"approval-id={approval}" in cells[1].split():
            words = re.fullmatch(r'Approved\. Owner: "([^"]+)"', cells[3])
            approved = bool(words and {source, anchor} <= set(words[1].split()))
            break
    if not approved:
        raise ValueError("Retirement needs recorded owner approval for the source and anchor.")
    lines = read(active).splitlines(keepends=True)
    if not 1 <= start <= end <= len(lines):
        raise ValueError("Missing or invalid retirement range.")
    original = lines[start - 1 : end]
    anchor_pattern = rf"(?<![\w-]){re.escape(anchor)}(?![\w-])"
    if not re.search(anchor_pattern, original[0]) or sum(bool(re.search(anchor_pattern, line)) for line in lines) != 1:
        raise ValueError("Retirement range must begin with the unique anchor.")
    if any(line.startswith(("|", "Worked well — ", "Learning use: ")) for line in original):
        raise ValueError("Retirement must preserve recorded learning history.")
    if source == "docs/LESSONS.md" and any("next-review=" in line for line in original):
        raise ValueError("A pending lesson needs a fresh review date or verified application.")
    prefix = f"RETIRED {today}: {reason} | source={source} | id={anchor}"
    if superseded:
        prefix += f" | superseded-by={superseded}"
    first = original[0].removesuffix("\n")
    entry = f"{prefix} | approval={approval} | {first}\n" + "".join(original[1:])
    entry = entry.removesuffix("\n") + "\n"
    old = read(archive) or ARCHIVE_HEADER
    if not old.endswith("\n"):
        old += "\n"
    saved = entry in old
    if not saved and (len(entry.splitlines()) > 3 or len((old + entry).splitlines()) > 150):
        raise ValueError("Retirement exceeds the learning log cap; request approved archival.")
    if write:
        if not saved:
            archive.write_text(old + entry, encoding="utf-8", newline="\n")
        active.write_text("".join(lines[: start - 1] + lines[end:]), encoding="utf-8", newline="\n")
    return entry


def fourth_review(root, rows, current):
    completed = sorted(
        {
            row["Review date"]
            for row in rows
            if valid_date(row.get("Review date", ""))
            and row["Review date"] <= current
            and all(row.get(key) for key in ("Suggestions made / accepted", "Resumes done / missed / failed"))
        }
    )
    if not completed or completed[-1] != current or len(completed) % 4:
        return []
    dates = set(completed[-4:])
    learning = root / "docs/learning"
    paths = sorted(
        path.relative_to(root).as_posix()
        for path in learning.rglob("*")
        if path.is_file() and not path.is_symlink() and not path.is_junction()
    )
    documents = [
        (name, read(root / name)) for name in ("DECISIONS.md", "docs/learning/skills.md", "docs/learning/dot.md")
    ]
    runs = root / "runs"
    if runs.is_dir() and not runs.is_symlink() and not runs.is_junction():
        for run in sorted(runs.iterdir()):
            for name in ("summary.md", "dot-review.md"):
                text = within_run(root, run.name, name)
                if text:
                    documents.append((f"runs/{run.name}/{name}", text))
    uses = defaultdict(set)
    coverage = set()
    for source, text in documents:
        for line in text.splitlines():
            if line.startswith("Learning review coverage: "):
                coverage.add(line.removeprefix("Learning review coverage: ").strip())
            match = re.fullmatch(r"Learning use: ([0-9-]+) \| (docs/learning/[^|]+) \| (\S.*)", line)
            if match:
                day, path, decision = match.groups()
                if path in paths and path != source and valid_date(day) and day <= current:
                    uses[path].add((day, decision))
    result = [f"DOT REVIEW {len(completed)}: {', '.join(completed[-4:])}"]
    for path in paths:
        active = sorted(use for use in uses[path] if use[0] in dates)
        last = max((day for day, _ in uses[path]), default="unavailable")
        decisions = "; ".join(dict.fromkeys(decision for _, decision in active)) or "none"
        result.append(f"DOT USE {path}: last {last}; {len(active)} documented use(s); decisions: {decisions}")
    unused = [path for path in paths if not any(day in dates for day, _ in uses[path])]
    result.append(f"DOT UNUSED: {', '.join(unused) or 'none'}")
    if dates - coverage:
        result.append(f"DOT COVERAGE incomplete: {', '.join(sorted(dates - coverage))}")
    return result


def lesson_outcomes(report, alarms):
    """Count distinct lesson IDs in a verified current cohort and retained alarm history."""
    if (
        report.get("version") != 1
        or report.get("status") not in {"ok", "failed"}
        or not isinstance(report.get("lessons"), list)
    ):
        raise ValueError("Invalid lesson outcome report.")
    current = {}
    for row in report["lessons"]:
        identity, status = row.get("id"), row.get("status")
        if not isinstance(identity, str) or status not in {"applied", "pending", "failed"}:
            raise ValueError("Invalid lesson outcome report.")
        if identity in current and current[identity] != status:
            raise ValueError("Conflicting lesson outcomes.")
        current[identity] = status
    failures = {identity for identity, status in current.items() if status == "failed"}
    if bool(failures) != (report["status"] == "failed"):
        raise ValueError("Invalid lesson outcome status.")
    reported = {row["Subject"] for row in alarms if row.get("Alarm", "").startswith("lesson-")}
    ids = set(report.get("cohort", current))
    if not ids <= current.keys():
        raise ValueError("Invalid lesson cohort.")
    resolved = {identity for identity in current.keys() & reported if current[identity] in {"applied", "pending"}}
    applied = sum(current[identity] == "applied" for identity in ids)
    return {
        "total": len(ids),
        "applied": applied,
        "applied/total": f"{applied}/{len(ids)}" if ids else "n/a",
        "reasoned": sum(current[identity] == "pending" for identity in ids),
        "alarmed": len(ids & (reported | failures)),
        "unresolved": len((reported - resolved) | failures),
        "resolved": len(resolved),
    }


def outcomes_line(path, alarms):
    try:
        counts = lesson_outcomes(json.loads(read(path)), alarms)
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return "ERROR lesson outcomes unavailable: missing or invalid evidence report"
    return "LESSON OUTCOMES " + ", ".join(f"{key}={value}" for key, value in counts.items())


def lesson_alarm_count(path, alarms, today):
    try:
        report = json.loads(read(path))
        failed = {row["id"] for row in report.get("lessons", []) if row["status"] == "failed"}
    except (AttributeError, KeyError, OSError, TypeError, ValueError):
        return 0
    return sum(
        row.get("Date") == today and row.get("Alarm", "").startswith("lesson-") and row.get("Subject") in failed
        for row in alarms
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description="Preview or record one approved retirement.")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--source", required=True)
    parser.add_argument("--anchor", required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--reason", required=True)
    parser.add_argument("--approval", required=True)
    parser.add_argument("--date", default=datetime.now(UTC).date().isoformat())
    parser.add_argument("--superseded-by", default="")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    try:
        entry = retire(
            args.root,
            source=args.source,
            anchor=args.anchor,
            start=args.start,
            end=args.end,
            reason=args.reason,
            approval=args.approval,
            today=args.date,
            superseded=args.superseded_by,
            write=args.write,
        )
    except (ValueError, OSError):
        print("Retirement refused. Check the source, anchor, approval and learning log caps.")
        return 1
    print(entry, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
