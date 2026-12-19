"""Harvest local learning signals for /end-session without model calls.

    uv run python scripts/harvest_check.py [--root PATH] [--date YYYY-MM-DD] [--dry-run]

Alarms (each fires once per subject; new ones are appended to docs/learning/alarms.md, which Dot reads too, and
printed for WAITING FOR YOU):
  usage-claude   a run's Claude session usage (or its tokens) is over 1.5x the median of the previous (up to 5) runs
                 measured the same way (percent rows against percent rows, token rows against token rows)
  usage-codex    the same for Codex's 5-hour usage
  fix-rounds     a part needed more than 2 fix rounds
  start-tokens   our part of a session's starting tokens (memory, skills, MCP, agents) exceeds 20,000 (PLAN point 31)
  my-minutes     the user's minutes went up two runs in a row
  promotion      a promotion in process.md is marked worse and is not reverted
  mode-comparison  the USAGE.md run table has at least 3 budget and 3 normal PRs
Also: an alarm whose fires are over half false (false alarms are logged in dot.md) is flagged for loosening or
dropping (the user's yes, HARNESS CHANGES); a paused Dot check must name a watch alarm that exists here, and when
that alarm fires the check goes back to Dot.

Cell formats in docs/USAGE.md: Claude % "S 2→14, W 72→76", or on paid credits its total tokens "T 139.2M" (input,
cache write, cache read and output from the session transcript; k or M allowed; free text may follow); Codex % "5h 1→56, W 0→25". The weekly part "W a→b" is optional
(no alarm reads it; a cell with only a W part is skipped); Fix rounds "c1 2, c2 1" or a number; My minutes a number (0 if none); Starting overhead a number ("12,000" ok). "n/a" is allowed only in Codex %
and Fix rounds (a run without Codex). "unknown" is allowed in Claude %, Codex %, Fix rounds and Starting overhead.
Those cells are counted by column in the output and supply no alarm value. Unreadable cells are reported once per cell
as SKIPPED and logged in alarms.md as "skipped-cell".

Runs marked budget or normal contribute to the comparison table between the mode-comparison markers in routing.md.
Unreadable or missing measurements on these runs are omitted from averages without a SKIPPED notice.
"""

import argparse
import re
import statistics
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

if __package__:
    from . import harvest_signals, learning_review
else:
    _HERE = str(Path(__file__).resolve().parent)
    if _HERE not in sys.path:
        sys.path.insert(0, _HERE)
    import harvest_signals
    import learning_review

ROOT = Path(__file__).resolve().parents[1]
_MODES = ("budget", "normal")
_MODE_ALARM = "mode-comparison"
_MODE_SUBJECT = "3-per-mode"
_MODE_MESSAGE = "3 PRs in each mode: propose which mode fits which kind of task (docs/learning/routing.md)"
_MODE_MIN_PRS = 3
ALARMS = (
    "usage-claude",
    "usage-codex",
    "fix-rounds",
    "start-tokens",
    "my-minutes",
    "promotion",
    _MODE_ALARM,
    "pr-trend",
    "recurring-bug",
    "core-event-loss",
    "lesson-unapplied",
    "lesson-expired",
    "lesson-evidence-drift",
)
USAGE_FACTOR = 1.5  # "up more than 50%"
BASELINE_RUNS = 5
MAX_FIX_ROUNDS = 2
START_TOKEN_CAP = 20_000
MIN_FIRES_FOR_FALSE_RATE = 2


def table(text: str, first_column: str) -> list[dict[str, str]]:
    """Rows of the first markdown table whose header starts with `first_column`, as {header: cell}."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if line.startswith("|") and cells and cells[0] == first_column:
            rows = []
            for row in lines[index + 2 :]:
                if not row.startswith("|"):
                    break
                values = [cell.strip() for cell in row.strip().strip("|").split("|")]
                rows.append(dict(zip(cells, values + [""] * (len(cells) - len(values)), strict=False)))
            return rows
    return []


def _column(row: dict[str, str], prefix: str) -> str:
    return next((value for key, value in row.items() if key.startswith(prefix)), "")


def delta(cell: str, label: str) -> float | None:
    """The used amount for `label` in a cell like "S 2→14, W 72→76" (label "S" -> 12)."""
    match = re.search(rf"(?<![A-Za-z0-9]){re.escape(label)}\s*(\d+(?:\.\d+)?)\s*(?:→|->)\s*(\d+(?:\.\d+)?)", cell)
    if not match:
        return None
    return float(match[2]) - float(match[1])


_UNITS = {"": 1, "k": 1_000, "M": 1_000_000}
_TOKENS = re.compile(r"(?<![A-Za-z0-9])T\s*(\d+(?:\.\d+)?)\s*(k|M)?(?![A-Za-z0-9.])")


def claude_tokens(cell: str) -> float | None:
    """Total Claude tokens in a cell like "T 139.2M (out 568k), €4.18" (-> 139200000)."""
    match = _TOKENS.search(cell or "")
    return float(match[1]) * _UNITS[match[2] or ""] if match else None


def number(cell: str) -> float | None:
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*", cell or "")
    return float(match[1]) if match else None


def fix_rounds(cell: str) -> list[tuple[str, int]]:
    if (single := number(cell)) is not None:
        return [("run", int(single))]
    return [(part, int(count)) for part, count in re.findall(r"([\w-]+)\s+(\d+)", cell or "")]


_FIX_PARTS = re.compile(r"[\w-]+\s+\d+(?:\s*,\s*[\w-]+\s+\d+)*")
NOT_APPLICABLE = "n/a"
NOT_APPLICABLE_COLUMNS = ("Codex %", "Fix rounds")  # runs without Codex; elsewhere n/a is SKIPPED (0 minutes = "0")
_UNKNOWN_COLUMNS = ("Claude %", "Codex %", "Fix rounds", "Starting overhead")


def _valid(column: str, cell: str) -> bool:
    if column == "Claude %":
        return delta(cell, "S") is not None or claude_tokens(cell) is not None
    if column == "Codex %":
        return delta(cell, "5h") is not None
    if column == "Fix rounds":
        return number(cell) is not None or _FIX_PARTS.fullmatch(cell.strip()) is not None
    if column == "Starting overhead":
        return number(cell.replace(",", "")) is not None
    return number(cell) is not None  # My minutes


def _usage_cell_status(
    runs: list[dict[str, str]], sessions: list[dict[str, str]]
) -> tuple[list[tuple[str, str]], dict[str, int]]:
    tables = (
        (runs, "Run", ("Claude %", "Codex %", "Fix rounds", "My minutes")),
        (sessions, "Session", ("Starting overhead",)),
    )
    skipped = []
    unknown = dict.fromkeys(_UNKNOWN_COLUMNS, 0)
    for rows, name_column, columns in tables:
        for row in rows:
            name = f"{row.get('Date', '?')} {row.get(name_column, '?')}"
            for column in columns:
                cell = _column(row, column).strip()
                normalized = cell.lower()
                allowed_na = column in NOT_APPLICABLE_COLUMNS and normalized == NOT_APPLICABLE
                if column in unknown and normalized == "unknown":
                    unknown[column] += 1
                elif not allowed_na and not _valid(column, cell):
                    skipped.append((f"{name}/{column}", cell))
    return skipped, unknown


def find_alarms(root: Path) -> list[tuple[str, str, str]]:
    """(alarm, subject, message) for every alarm condition in the current files."""
    found = []
    usage_text = _read(root / "docs" / "USAGE.md")
    runs = table(usage_text, "Date")
    series = (
        ("usage-claude", "Claude %", "S", lambda cell: delta(cell, "S")),
        ("usage-claude", "Claude %", "T", claude_tokens),
        ("usage-codex", "Codex %", "5h", lambda cell: delta(cell, "5h")),
    )
    for alarm, column, label, measure in series:
        used = [(row.get("Run", "?"), measure(_column(row, column))) for row in runs]
        used = [(run, value) for run, value in used if value is not None]
        for index in range(1, len(used)):
            run, value = used[index]
            baseline = statistics.median(v for _, v in used[max(0, index - BASELINE_RUNS) : index])
            if baseline > 0 and value > USAGE_FACTOR * baseline:
                found.append((alarm, run, f"{run}: {label} usage {value:g} vs median {baseline:g} of earlier runs"))
    for row in runs:
        cell = row.get("Fix rounds", "")
        if not _valid("Fix rounds", cell):
            continue
        for part, count in fix_rounds(cell):
            if count > MAX_FIX_ROUNDS:
                run = row.get("Run", "?")
                found.append(("fix-rounds", f"{run}/{part}", f"{run}: {part} needed {count} fix rounds"))
    minutes = [(row.get("Run", "?"), number(row.get("My minutes", ""))) for row in runs]
    minutes = [(run, value) for run, value in minutes if value is not None]
    for index in range(2, len(minutes)):
        (_, a), (_, b), (run, c) = minutes[index - 2 : index + 1]
        if a < b < c:
            found.append(("my-minutes", run, f"{run}: your minutes went up twice in a row ({a:g} → {b:g} → {c:g})"))
    for row in _sessions(usage_text):
        tokens = number(row.get("Starting overhead (tokens)", "").replace(",", ""))
        if tokens is not None and tokens > START_TOKEN_CAP:
            session = f"{row.get('Date', '?')} {row.get('Session', '')}".strip()
            message = f"{session}: our part of the starting tokens was {tokens:,.0f} (cap {START_TOKEN_CAP:,})"
            found.append(("start-tokens", session, message))
    for row in table(_read(root / "docs" / "learning" / "process.md"), "Date"):
        status = row.get("Status", "").lower()
        if "worse" in status and "revert" not in status:
            name = row.get("Name", "?")
            found.append(("promotion", name, f"promotion '{name}' made things worse and is not reverted"))
    return found


def _sessions(usage_text: str) -> list[dict[str, str]]:
    marker = usage_text.find("## Sessions")
    return table(usage_text[marker:], "Date") if marker != -1 else []


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def _euros(cell: str) -> float | None:
    match = re.search(r"€(\d+(?:\.\d+)?)", cell)
    return float(match[1]) if match else None


def _total_fixes(cell: str) -> int | None:
    return sum(count for _, count in fix_rounds(cell)) if _valid("Fix rounds", cell) else None


def _mode_table(modes: dict[str, list[dict[str, str]]]) -> str:
    millions = 1_000_000
    measures: tuple[tuple[str, Callable[[str], float | None], Callable[[float], str]], ...] = (
        ("Claude %", claude_tokens, lambda value: f"{value / millions:.2f}M"),
        ("Claude %", _euros, lambda value: f"€{value:.2f}"),
        ("Codex %", claude_tokens, lambda value: f"{value / millions:.2f}M"),
        ("My minutes", number, _compact_decimal),
        ("Fix rounds", _total_fixes, _compact_decimal),
        ("Gate failures", number, _compact_decimal),
        ("Vibe findings", number, _compact_decimal),
    )
    lines = [
        "| Mode | PRs | Claude tokens | Euros | Codex tokens | My minutes | Fix rounds | Gate failures | Vibe findings |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for mode, rows in modes.items():
        cells = [mode, str(len(rows))]
        for column, parse, render in measures:
            values = [value for row in rows if (value := parse(_column(row, column))) is not None]
            cell = render(statistics.mean(values)) if values else "n/a"
            if 0 < len(values) < len(rows):
                cell += f" (n={len(values)})"
            cells.append(cell)
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def _compact_decimal(value: float) -> str:
    return f"{value:.1f}".removesuffix(".0")


def _write_mode_table(path: Path, modes: dict[str, list[dict[str, str]]]) -> None:
    if not path.exists():
        return
    with path.open(encoding="utf-8", errors="surrogateescape", newline="") as routing:
        lines = routing.readlines()
    start = None
    for index, line in enumerate(lines):
        marker = line.rstrip("\r\n")
        if start is None and marker == "<!-- mode-comparison:start -->":
            start = index + 1
            newline = line[len(marker) :]
        elif start is not None and marker == "<!-- mode-comparison:end -->":
            comparison = _mode_table(modes).replace("\n", newline)
            if "".join(lines[start:index]) != comparison:
                path.write_text(
                    "".join(lines[:start]) + comparison + "".join(lines[index:]),
                    encoding="utf-8",
                    errors="surrogateescape",
                    newline="",
                )
            return


def _harvest_fixes(cell):
    if re.fullmatch(r"[0-9]+", cell):
        return int(cell)
    if _FIX_PARTS.fullmatch(cell):
        parts = fix_rounds(cell)
        counts = dict(parts)
        if all(counts[part] == count for part, count in parts):
            return sum(counts.values())
    return None


def _cell(value):
    return value.replace("|", "&#124;")


def _alarm_row(today, alarm, subject, message):
    return f"| {today} | {alarm} | {_cell(subject)} | {_cell(message)} |"


def _append_rows(path, rows, out, *, write, header="", budget=3, cap=150):
    if not rows:
        return
    old = _read(path) or header
    available = min(budget, max(0, cap - len(old.splitlines())))
    accepted, remaining = rows[:available], rows[available:]
    if remaining:
        out.append(f"REVIEW {path.name}: log cap; retain pending entries in the run summary for approved archival")
        out.extend(f"PENDING {row}" for row in remaining)
    if write and accepted:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            old.rstrip("\n") + ("\n" if old else "") + "\n".join(accepted) + "\n", encoding="utf-8", newline="\n"
        )


def _logged_alarms(path: Path) -> list[dict[str, str]]:
    return table(_read(path.with_name("alarms-archive.md")), "Date") + table(_read(path), "Date")


def record_lesson_alarms(root, today, alarms):
    path = root / "docs/learning/alarms.md"
    seen = {(row["Alarm"], row["Subject"]) for row in _logged_alarms(path)}
    rows, out = [], []
    for alarm, subject, message in alarms:
        key = (alarm, _cell(subject))
        if key not in seen:
            seen.add(key)
            rows.append(_alarm_row(today, alarm, subject, message))
            out.append(f"ALARM {alarm}: {message}")
    _append_rows(path, rows, out, write=True, header=_ALARMS_HEADER)
    if rows:
        dot = _read(root / "docs/learning/dot.md")
        fired_now = {line.split("|")[2].strip() for line in rows}
        out.extend(_watch_lines(dot, fired_now))
    return out


def _watch_lines(dot, fired_now):
    paused = table(dot[dot.find("## Paused checks") :], "Check") if "## Paused checks" in dot else []
    for row in paused:
        check_name, watch = row.get("Check", "?"), row.get("Watch alarm", "")
        if watch not in ALARMS:
            yield f"ERROR paused check '{check_name}': watch alarm '{watch}' does not exist; add it first"
        elif watch in fired_now:
            yield f"BACK TO DOT: check '{check_name}' (its watch alarm '{watch}' fired)"


def check(
    root: Path, today: str, *, write: bool = True, dot_review: str | None = None, lesson_report: Path | None = None
) -> list[str]:
    learning = root / "docs" / "learning"
    alarms_file = learning / "alarms.md"
    logged = _logged_alarms(alarms_file)
    seen = {(row.get("Alarm", ""), row.get("Subject", "")) for row in logged}
    dot = _read(learning / "dot.md")
    false_rows = table(dot[dot.find("## False alarms") :], "Date") if "## False alarms" in dot else []
    out, new_rows = [], []
    fired_now = set()
    usage_text = _read(root / "docs/USAGE.md")
    runs = table(usage_text, "Date")
    for index, row in enumerate(runs, 1):
        day = row["Date"]
        if (
            re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day)
            and day >= "2026-12-13"
            and not harvest_signals.PR.fullmatch(row.get("PR id", ""))
        ):
            out.append(f"ERROR USAGE.md data row {index}: missing or invalid PR number (expected #123).")
    # Older findings come first so moving them preserves the recurrence subject.
    findings, finding_notes = harvest_signals.recurring(
        [
            *harvest_signals.finding_rows(_read(learning / "findings-archive.md")),
            *harvest_signals.finding_rows(_read(learning / "findings.md")),
        ]
    )
    losses, loss_notes = harvest_signals.event_losses(root)
    trends, trend_notes = [], []
    if any(line.startswith("| Date | Run |") and " | PR id |" in line for line in usage_text.splitlines()):
        trends, trend_notes = harvest_signals.trends(harvest_signals.pr_observations(root, runs, table, _harvest_fixes))
    for alarm, subject, message in [*find_alarms(root), *trends, *findings, *losses]:
        key = alarm, _cell(subject)
        if key in seen:
            continue
        seen.add(key)
        fired_now.add(alarm)
        out.append(f"ALARM {alarm}: {message}")
        new_rows.append(_alarm_row(today, alarm, subject, message))

    modes: dict[str, list[dict[str, str]]] = {mode: [] for mode in _MODES}
    for row in runs:
        mode = row.get("Mode", "").lower()
        if mode in modes:
            modes[mode].append(row)
    if write:
        _write_mode_table(learning / "routing.md", modes)
    if all(len(rows) >= _MODE_MIN_PRS for rows in modes.values()) and (_MODE_ALARM, _MODE_SUBJECT) not in seen:
        seen.add((_MODE_ALARM, _MODE_SUBJECT))
        fired_now.add(_MODE_ALARM)
        out.append(f"MODE COMPARISON: {_MODE_MESSAGE}")
        new_rows.append(f"| {today} | {_MODE_ALARM} | {_MODE_SUBJECT} | {_MODE_MESSAGE} |")

    invalid, unknown = _usage_cell_status(runs, _sessions(usage_text))
    if any(unknown.values()):
        counts = ", ".join(f"{column} {count}" for column, count in unknown.items())
        out.append(f"UNKNOWN usage cells per column: {counts} (not alarms)")

    skipped = [(subject, cell) for subject, cell in invalid if ("skipped-cell", subject) not in seen]
    if skipped:
        listed = "; ".join(f"{subject} '{cell}'" for subject, cell in skipped)
        out.append(f"SKIPPED {len(skipped)} USAGE.md cell(s) not in the agreed format (no alarm checked): {listed}")
        for subject, cell in skipped:
            seen.add(("skipped-cell", subject))
            new_rows.append(f"| {today} | skipped-cell | {subject} | '{cell}' not in the agreed format |")

    fired = {}
    for alarm, _ in seen:
        fired[alarm] = fired.get(alarm, 0) + 1
    for alarm in ALARMS:
        false = sum(1 for row in false_rows if row.get("Alarm") == alarm)
        key = ("false-rate", alarm)
        if fired.get(alarm, 0) >= MIN_FIRES_FOR_FALSE_RATE and false * 2 > fired[alarm] and key not in seen:
            seen.add(key)
            message = f"{false} of {fired[alarm]} '{alarm}' alarms were false: loosen or drop it (your yes)"
            out.append(f"REVIEW {alarm}: {message}")
            new_rows.append(f"| {today} | false-rate | {alarm} | {message} |")

    out.extend(_watch_lines(dot, fired_now))
    reserved = learning_review.lesson_alarm_count(lesson_report, logged, today) if lesson_report is not None else 0
    _append_rows(alarms_file, new_rows, out, write=write, header=_ALARMS_HEADER, budget=max(0, 3 - reserved))
    out.extend(trend_notes + finding_notes + loss_notes)
    process = learning / "process.md"
    history = _read(process) + "\n" + _read(learning / "process-archive.md")
    known_runs = set(re.findall(r"^Worked well — ([^ ]+) · ", history, re.MULTILINE))
    worked = [
        line for run, line in harvest_signals.worked_well(root, runs, _harvest_fixes).items() if run not in known_runs
    ]
    _append_rows(process, worked, out, write=write, cap=140)
    out.extend(worked)
    if dot_review:
        out.extend(learning_review.fourth_review(root, table(dot, "Review date"), dot_review))
    if lesson_report is not None:
        out.append(learning_review.outcomes_line(lesson_report, logged))
    return out


_ALARMS_HEADER = """# Harvest alarms

Written by scripts/harvest_check.py at each /end-session; each alarm appears once. Dot reads this file.
Cap: 150 lines.

| Date | Alarm | Subject | Message |
|------|-------|---------|---------|
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--date", default=datetime.now(UTC).date().isoformat())
    parser.add_argument("--dry-run", action="store_true", help="print without writing files")
    parser.add_argument("--dot-review", help="date of the completed Dot review being prepared")
    parser.add_argument("--lesson-report", type=Path, help="lesson checker JSON report for this closeout")
    args = parser.parse_args(argv)
    getattr(sys.stdout, "reconfigure", lambda **_: None)(errors="replace")
    lines = check(
        args.root, args.date, write=not args.dry_run, dot_review=args.dot_review, lesson_report=args.lesson_report
    )
    print("\n".join(lines) if lines else "harvest_check: no new alarms")
    return int(any(line.startswith("ERROR lesson outcomes") for line in lines))


if __name__ == "__main__":
    sys.exit(main())
