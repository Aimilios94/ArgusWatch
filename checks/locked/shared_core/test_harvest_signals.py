"""Measure comparable PR observations and replay the local learning signals."""

import json

import pytest

from scripts import harvest_check

TODAY = "2026-12-13"
USAGE = (
    "| Date | Run | Claude % | Codex % | Fix rounds | My minutes | Gate failures | PR id | First gate outcome |\n"
    "|---|---|---|---|---|---|---|---|---|\n"
)
USAGE_EVIDENCE = "| Service | Model | Unit | Measured | Window |\n|---|---|---|---|---|\n"


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def row(run, *, pr="", fixes="0", outcome="", failures="0", day=TODAY):
    return f"| {day} | {run} | S 0→1 | n/a | {fixes} | 0 | {failures} | {pr} | {outcome} |\n"


def summary(root, run, outcome, measurements="", practice=""):
    write(
        root,
        f"runs/{run}/summary.md",
        f"## Usage\n\n### Harvest evidence\nFirst full gate: {outcome}\n"
        f"{f'Practice: {practice}\n' if practice else ''}{USAGE_EVIDENCE}{measurements}",
    )


def test_median_windows(tmp_path):
    rows = []
    for i in range(1, 11):
        prior = i <= 5
        full = "PASS" if i in {1, 2, 3, 4, 6, 7} else "FAIL"
        rows.append(row(f"run-{i}", pr=f"#{i}", fixes="2" if prior else "c1 1, c2 2", outcome=full))
        summary(
            tmp_path,
            f"run-{i}",
            full,
            f"| Claude | sonnet | tokens | {10 if prior else 15} | - |\n"
            f"| Codex | sol | pp | 0→{2 if prior else 3} | shared |\n"
            f"| Vibe | large | tokens | {0 if prior else 1} | - |\n",
        )
    write(tmp_path, "docs/USAGE.md", USAGE + "".join(rows[:9]) + rows[3])
    out = harvest_check.check(tmp_path, TODAY, write=False)
    assert "PR TREND unavailable: 9 of 10 completed PRs" in out
    assert not any(line.startswith("ALARM pr-trend") for line in out)

    write(tmp_path, "docs/USAGE.md", USAGE + "".join(rows) + rows[0] + row("combined-session", fixes="20"))
    out = harvest_check.check(tmp_path, TODAY, write=False)
    alarms = [line for line in out if line.startswith("ALARM pr-trend")]
    assert len(alarms) == 5
    assert all("PRs #1, #2, #3, #4, #5 vs #6, #7, #8, #9, #10" in line for line in alarms)
    assert any("fix rounds:" in line and "medians 2 → 3 rounds" in line for line in alarms)
    assert any("first-pass rates 80% → 40%" in line and "medians 100 → 0%" in line for line in alarms)
    assert any("Claude / sonnet / tokens:" in line and "medians 10 → 15 tokens" in line for line in alarms)
    assert any("Codex / sol / pp:" in line and "medians 2 → 3 pp" in line for line in alarms)
    assert any(
        "Vibe / large / tokens:" in line and "zero baseline, absolute increase 1 tokens" in line for line in alarms
    )

    summary(tmp_path, "run-10", "PASS", "| Claude | sonnet | tokens | 15 | - |\n| Codex | sol | pp | 70→2 | reset |\n")
    out = harvest_check.check(tmp_path, TODAY, write=False)
    assert any(line.startswith("PR TREND Codex / sol / pp unavailable") for line in out)
    assert any(line.startswith("PR TREND first full gate unavailable") for line in out)
    assert any(line.startswith("PR TREND Vibe / large / tokens unavailable") for line in out)


@pytest.mark.parametrize("pr", ["", "n/a", "#0", "#42"])
def test_new_usage_row_requires_pr_number(tmp_path, pr):
    usage = (
        USAGE
        + row("old", day="2026-12-12")
        + row("new", pr=pr)
        + row("next-day", day="2026-12-14")
        + row("undated", day="unknown")
    )
    write(tmp_path, "docs/USAGE.md", usage)
    out = harvest_check.check(tmp_path, TODAY, write=False)
    error = "ERROR USAGE.md data row {}: missing or invalid PR number (expected #123)."
    assert [line for line in out if line.startswith("ERROR")] == (
        [error.format(3)] if pr == "#42" else [error.format(2), error.format(3)]
    )
    assert f"PR TREND unavailable: {1 if pr == '#42' else 0} of 10 completed PRs" in out


@pytest.mark.parametrize(
    ("previous", "next_value", "expected"), [(0, 0, False), (10, 0, False), (10, 14, False), (10, 15, True)]
)
def test_pr_usage_threshold(tmp_path, previous, next_value, expected):
    rows = []
    for i in range(1, 11):
        rows.append(row(f"run-{i}", pr=f"#{i}", outcome="PASS"))
        summary(tmp_path, f"run-{i}", "PASS", f"| Codex | sol | tokens | {previous if i <= 5 else next_value} | - |\n")
    write(tmp_path, "docs/USAGE.md", USAGE + "".join(rows))
    out = harvest_check.check(tmp_path, TODAY, write=False)
    assert any(line.startswith("ALARM pr-trend: Codex / sol / tokens") for line in out) is expected
    assert not any(line.startswith("ALARM pr-trend: fix rounds") for line in out)
    assert not any(line.startswith("ALARM pr-trend: first full gate") for line in out)


@pytest.mark.parametrize(
    ("window", "start", "end", "available"), [("same", 3, 6, True), ("reset", 3, 6, False), ("same", 2, 6, False)]
)
def test_multiple_runs_per_pr(tmp_path, window, start, end, available):
    rows = []
    for i in range(1, 11):
        rows.append(row(f"run-{i}", pr=f"#{i}", fixes="part-a 1, part-a 1", outcome="PASS"))
        summary(tmp_path, f"run-{i}", "PASS", "| Codex | sol | pp | 0→3 | same |\n")
        rows.append(row(f"part-{i}", pr=f"#{i}", fixes="part-b 1"))
        summary(tmp_path, f"part-{i}", "PARTIAL", f"| Codex | sol | pp | {start}→{end} | {window} |\n")
    rows.append(rows[0])
    write(tmp_path, "docs/USAGE.md", USAGE + "".join(rows))
    out = harvest_check.check(tmp_path, TODAY, write=False)
    assert any("fix rounds:" in line and "medians 2 → 2 rounds" in line for line in out)
    assert any("Codex / sol / pp:" in line and "medians 6 → 6 pp" in line for line in out) is available
    assert any("Codex / sol / pp unavailable" in line for line in out) is not available


def test_recurrence(tmp_path):
    header = "| # | Date | Bug | Type | Caught by | Fix | Status |\n|---|---|---|---|---|---|---|\n"
    initial = (
        "| 1 | today | a | recovery | test | change | confirmed |\n"
        "| 2 | today | b | recovery | review | change | confirmed |\n"
        "| 2 | today | b | recovery | review | change | confirmed |\n"
        "| 3 | today | c | Recovery | test | change | confirmed |\n"
        "| 4 | today | d | recovery | review | change | false positive |\n"
        "| 5 | today | e | recovery | review | change | rejected |\n"
        "| 6 | today | f | recovery | review | change | pending |\n"
    )
    path = "docs/learning/findings.md"
    write(tmp_path, path, header + initial)
    assert harvest_check.check(tmp_path, TODAY) == ["REVIEW findings: ambiguous classification for 6"]
    third = "| 7 | today | g | recovery | review | change | confirmed |\n"
    write(tmp_path, path, header + initial + third)
    out = harvest_check.check(tmp_path, TODAY)
    assert out[0] == "ALARM recurring-bug: recovery: 3 confirmed findings (1, 2, 7); propose a regression or hook"
    fourth = "| 8 | today | h | recovery | review | change | confirmed |\n"
    write(tmp_path, path, header + initial + third + fourth)
    assert harvest_check.check(tmp_path, TODAY) == ["REVIEW findings: ambiguous classification for 6"]
    alarms = (tmp_path / "docs/learning/alarms.md").read_text(encoding="utf-8")
    assert alarms.count("| recurring-bug | recovery / 1, 2, 7 |") == 1


def test_worked_well(tmp_path):
    rows = (
        row("good", pr="#1", outcome="PASS", fixes="first 0, second 0")
        + row("retry", pr="#2", outcome="PASS", failures="1")
        + row("partial", pr="#3", outcome="PASS")
        + row("no-evidence", pr="#4", outcome="PASS")
        + row("fixed", pr="#5", outcome="PASS", fixes="first 0, second 1")
        + row("count-missing", pr="#6", outcome="PASS", failures="")
        + row("first-failed", pr="#7", outcome="FAIL")
        + row("conflict", pr="#8", outcome="PASS")
        + row("conflict", pr="#8", outcome="PASS", fixes="part-a 0")
    )
    write(tmp_path, "docs/USAGE.md", USAGE + rows)
    for run in ("good", "retry", "fixed", "count-missing", "first-failed", "conflict"):
        summary(tmp_path, run, "PASS", practice="Pin the first gate attempt")
    summary(tmp_path, "partial", "PARTIAL", practice="Pin the first gate attempt")
    expected = "Worked well — good · Pin the first gate attempt · first gate pass · 0 fix rounds"
    process = tmp_path / "docs/learning/process.md"
    assert expected in harvest_check.check(tmp_path, TODAY, write=False)
    assert not process.exists()
    assert expected in harvest_check.check(tmp_path, TODAY)
    assert process.read_text(encoding="utf-8") == expected + "\n"
    process.rename(process.with_name("process-archive.md"))
    assert expected not in harvest_check.check(tmp_path, TODAY)
    assert not process.exists()


def event(run, operation):
    return json.dumps({"utc": "2026-12-13T04:05:06+00:00", "run": run, "head": "a" * 40, "operation": operation}) + "\n"


def test_core_event_loss(tmp_path):
    ledger = "runs/gate/core-event-failures.jsonl"
    assert harvest_check.check(tmp_path, TODAY, write=False) == []
    write(tmp_path, ledger, event("build", "1") + event("build", "2") + event("review", "3") + "{\n")
    assert harvest_check.check(tmp_path, TODAY, write=False) == [
        "ALARM core-event-loss: build: 2 failed core-event write(s); 3 across runs build, review",
        "ALARM core-event-loss: review: 1 failed core-event write(s); 3 across runs build, review",
        "REVIEW core-event-loss: unreadable failure record(s)",
    ]


def test_alarm_replay(tmp_path):
    dot = "## Paused checks\n| Check | Paused on | Watch alarm | Reconsider at |\n|---|---|---|---|\n"
    write(tmp_path, "docs/learning/dot.md", dot + "| Instrumentation | today | core-event-loss | review 4 |\n")
    ledger = "runs/gate/core-event-failures.jsonl"
    write(tmp_path, ledger, event("r1", "1"))
    expected = [
        "ALARM core-event-loss: r1: 1 failed core-event write(s); 1 across runs r1",
        "BACK TO DOT: check 'Instrumentation' (its watch alarm 'core-event-loss' fired)",
    ]
    alarms = tmp_path / "docs/learning/alarms.md"
    assert harvest_check.check(tmp_path, TODAY, write=False) == expected
    assert not alarms.exists()
    assert harvest_check.check(tmp_path, TODAY) == expected
    saved = alarms.read_bytes()
    assert harvest_check.check(tmp_path, "2026-12-14") == []
    assert alarms.read_bytes() == saved


def test_alarm_overflow_is_reported_and_retained(tmp_path):
    ledger = "runs/gate/core-event-failures.jsonl"
    events = "".join(event(f"r{i}", str(i)) for i in range(4))
    write(tmp_path, ledger, events)
    out = harvest_check.check(tmp_path, TODAY)
    alarms = tmp_path / "docs/learning/alarms.md"
    assert alarms.read_text(encoding="utf-8").count("| core-event-loss |") == 3
    assert len([line for line in out if line.startswith("PENDING ") and "| r3 |" in line]) == 1
    assert harvest_check.check(tmp_path, "2026-12-14") == [
        "ALARM core-event-loss: r3: 1 failed core-event write(s); 4 across runs r0, r1, r2, r3"
    ]
    assert alarms.read_text(encoding="utf-8").count("| core-event-loss |") == 4
