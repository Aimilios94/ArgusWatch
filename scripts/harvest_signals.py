"""PR measures and local records used by the learning harvest."""

import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from decimal import Decimal
from itertools import pairwise
from statistics import median

RUN = re.compile(r"[\w.-]+", re.ASCII)
PR = re.compile(r"#[1-9][0-9]*")
FULL = ("PASS", "FAIL")
WINDOW = 5


def read(path):
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def within_run(root, run, filename):
    if not RUN.fullmatch(run) or run in {".", ".."}:
        return ""
    directory = root / "runs" / run
    path = directory / filename
    if any(item.is_symlink() or item.is_junction() for item in (root / "runs", directory, path)):
        return ""
    return read(path)


def section(text, heading):
    section_match = re.search(rf"^{re.escape(heading)}\n(.*?)(?=^#{{1,3}} |\Z)", text, re.MULTILINE | re.DOTALL)
    return section_match[1] if section_match else ""


def field(text, label):
    values = re.findall(rf"^{re.escape(label)}: (\S[^\n]*)$", text, re.MULTILINE)
    return values[0].strip() if len(values) == 1 else ""


def usage(rows):
    measures = defaultdict(list)
    for row in rows:
        series = tuple(row.get(key, "") for key in ("Service", "Model", "Unit"))
        service, model, unit = series
        if not service or not model or unit not in {"tokens", "pp"}:
            continue
        amount = row.get("Measured", "")
        window = row.get("Window", "")
        if unit == "tokens" and re.fullmatch(r"[0-9]+", amount) and window == "-":
            measures[series].append((Decimal(amount), window))
        elif unit == "pp":
            match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(?:→|->)([0-9]+(?:\.[0-9]+)?)", amount)
            if match and RUN.fullmatch(window):
                start, end = map(Decimal, match.groups())
                if 0 <= start <= end <= 100:
                    measures[series].append((end - start, window, start, end))
        measures.setdefault(series, [])
    # A run reports at most one measurement per service, model and unit.
    counts = Counter(tuple(row.get(key, "") for key in ("Service", "Model", "Unit")) for row in rows)
    return {key: values[0] if counts[key] == len(values) == 1 else None for key, values in measures.items()}


def totals(per_run, key):
    values = [part.get(key) for part in per_run]
    if None in values:
        return None
    if key[-1] == "pp":
        if len({value[1] for value in values}) != 1:
            return None
        intervals = sorted(value[2:] for value in values)
        if any(end > start for (_, end), (start, _) in pairwise(intervals)):
            return None
    return sum(value[0] for value in values)


def pr_observations(root, runs, table, fix_parts):
    groups = {}
    linked = defaultdict(set)
    for row in runs:
        pr, run = row.get("PR id", ""), row.get("Run", "")
        if not PR.fullmatch(pr):
            continue
        group = groups.get(pr, {})
        if run not in group:
            groups.pop(pr, None)
            groups[pr] = group
        group.setdefault(run, set()).add((row.get("Fix rounds", ""), row.get("First gate outcome", "")))
        linked[run].add(pr)
    observations = []
    for pr, group in groups.items():
        fixes, first, per_run = [], set(), []
        for run, rows in group.items():
            summary = section(within_run(root, run, "summary.md"), "### Harvest evidence")
            per_run.append(usage(table(summary, "Service")))
            if len(rows) != 1 or len(linked[run]) != 1 or not RUN.fullmatch(run) or run in {".", ".."}:
                fixes.append(None)
                first.add("unknown")
                continue
            fix, outcome = next(iter(rows))
            fixes.append(fix_parts(fix))
            if outcome:
                if outcome == "PARTIAL":
                    continue
                first.add(outcome if outcome in FULL and outcome == field(summary, "First full gate") else "unknown")
        measures = {
            ("fix rounds",): None if None in fixes else sum(fixes),
            ("first full gate",): 100 if first == {"PASS"} else 0 if first == {"FAIL"} else None,
        }
        for key in set().union(*(part.keys() for part in per_run)):
            measures[key] = totals(per_run, key)
        observations.append((pr, measures))
    return observations


def trends(observations):
    if len(observations) < 2 * WINDOW:
        return [], [f"PR TREND unavailable: {len(observations)} of 10 completed PRs"]
    previous, recent = observations[-2 * WINDOW : -WINDOW], observations[-WINDOW:]
    ending = recent[-1][0]
    subjects = f"PRs {', '.join(pr for pr, _ in previous)} vs {', '.join(pr for pr, _ in recent)}"
    alarms, notes = [], []
    keys = sorted(set().union(*(values.keys() for _, values in previous + recent)))
    if not any(len(key) == 3 for key in keys):
        notes.append(f"PR TREND usage unavailable: {subjects}")
    for key in keys:
        earlier = [values.get(key) for _, values in previous]
        later = [values.get(key) for _, values in recent]
        label = " / ".join(key)
        if None in earlier or None in later:
            notes.append(f"PR TREND {label} unavailable: {subjects}")
            continue
        before, after = median(earlier), median(later)
        passing = key == ("first full gate",)
        units = "%" if passing else f" {key[-1]}" if len(key) == 3 else " rounds"
        threshold = "≤ 0.5× prior median" if passing else "≥ 1.5× prior median"
        direction = "flat" if after == before else "up" if after > before else "down"
        message = f"{label}: {subjects}; medians {before:g} → {after:g}{units} ({direction}); threshold {threshold}"
        if passing:
            message += f"; first-pass rates {sum(earlier) / WINDOW:g}% → {sum(later) / WINDOW:g}%"
            regression = before > 0 and 2 * after <= before
        else:
            regression = (before > 0 and 2 * after >= 3 * before) or (before == 0 and after > 0)
            if before == 0 and after > 0:
                message += f"; zero baseline, absolute increase {after:g}{units}"
        if regression:
            alarms.append(("pr-trend", f"PR / {label} / {ending}", message))
        notes.append(f"PR TREND {message}")
    return alarms, notes


def finding_rows(text):
    """Keep Markdown-escaped pipes and exact Type strings in the findings table."""
    header = None
    for line in text.splitlines():
        if not line.startswith("|"):
            if header:
                break
            continue
        cells = [cell.strip(" \t") for cell in re.split(r"(?<!\\)\|", line[1:-1])]
        if header is None:
            if cells[0] == "#":
                header = cells
            continue
        if not re.fullmatch(r"[ :\-]+", cells[0]):
            yield dict(zip(header, cells, strict=False))


def recurring(rows):
    kinds = defaultdict(list)
    findings = defaultdict(set)
    ambiguous = []
    for row in rows:
        identity, kind = row.get("#", ""), row.get("Type", "")
        status = row.get("Status", "").casefold()
        fix = row.get("Fix", "").casefold()
        excluded = re.match(r"(?:false[- ]positive|(?:finding )?rejected)\b", kind.casefold()) or re.match(
            r"(?:false[- ]positive|(?:finding )?rejected)\b", fix
        )
        if excluded or status in {"false positive", "false-positive", "rejected"}:
            classification = "excluded"
        elif kind and (
            status == "confirmed" or not status and fix and fix not in {"n/a", "pending", "none", "tbd", "unknown", "-"}
        ):
            classification = "confirmed"
        else:
            classification = "ambiguous"
        if identity:
            findings[identity].add((kind, classification))
    for identity, states in findings.items():
        if len(states) != 1 or next(iter(states))[1] == "ambiguous":
            ambiguous.append(identity)
            continue
        kind, classification = next(iter(states))
        if classification == "confirmed":
            kinds[kind].append(identity)
    alarms = [
        (
            "recurring-bug",
            f"{kind} / {', '.join(ids[:3])}",
            f"{kind}: {len(ids)} confirmed findings ({', '.join(ids)}); propose a regression or hook",
        )
        for kind, ids in kinds.items()
        if len(ids) >= 3
    ]
    notes = [f"REVIEW findings: ambiguous classification for {', '.join(ambiguous)}"] if ambiguous else []
    return alarms, notes


def event_losses(root):
    records, invalid = [], False
    try:
        lines = within_run(root, "gate", "core-event-failures.jsonl").splitlines()
    except (OSError, UnicodeError):
        lines, invalid = [], True
    for line in lines:
        try:
            row = json.loads(line)
            run, operation = row["run"], row["operation"]
            datetime.fromisoformat(row["utc"])
            if not isinstance(run, str) or not run.strip() or not run.isprintable():
                raise ValueError
            if not isinstance(operation, str) or not operation:
                raise ValueError
            head = row["head"]
            if head is not None and not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", head):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            invalid = True
            continue
        records.append(run)
    counts = Counter(records)
    alarms = [
        (
            "core-event-loss",
            run,
            f"{run}: {count} failed core-event write(s); {len(records)} across runs {', '.join(counts)}",
        )
        for run, count in counts.items()
        if count >= 1
    ]
    return alarms, ["REVIEW core-event-loss: unreadable failure record(s)"] if invalid else []


def worked_well(root, runs, fix_parts):
    groups = defaultdict(set)
    for row in runs:
        groups[row.get("Run", "")].add(
            (row.get("First gate outcome"), row.get("Gate failures"), row.get("Fix rounds", ""))
        )
    work = {}
    for run, rows in groups.items():
        if len(rows) != 1:
            continue
        outcome, failures, fixes = next(iter(rows))
        summary = section(within_run(root, run, "summary.md"), "### Harvest evidence")
        practice = field(summary, "Practice")
        if (
            practice
            and field(summary, "First full gate") == "PASS"
            and outcome == "PASS"
            and failures == "0"
            and fix_parts(fixes) == 0
        ):
            work[run] = f"Worked well — {run} · {practice} · first gate pass · 0 fix rounds"
    return work
