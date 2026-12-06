"""Contract: scripts/harvest_check.py (PLAN v2 point 23), run at every /end-session, zero tokens.

check(root, today, write=True) -> printed lines. It reads <root>/docs/USAGE.md and <root>/docs/learning/{process,
dot,alarms}.md. Alarms: usage-claude / usage-codex (a run's session or 5-hour usage over 1.5x the median of up to 5
earlier runs; Claude may instead give total tokens "T 139.2M", k or M allowed, compared only with other token runs;
the weekly "W a→b" part is optional, a cell with only a W part is skipped),
fix-rounds (a part over 2), start-tokens (a session over START_TOKEN_CAP = 20,000, our part only: PLAN point 31), my-minutes (up two
runs in a row), promotion (a process.md row marked worse, not reverted). Each (alarm, subject) shows once: new ones
print as "ALARM <id>: ..." and are appended to alarms.md. An alarm fired at least twice with over half its fires
logged as false in dot.md prints "REVIEW <id>: ..." once. A paused check in dot.md whose watch alarm doesn't exist
prints "ERROR ..."; one whose watch alarm fires now prints "BACK TO DOT: ...". A cell the alarms read that isn't in
the agreed format (empty or half-parsable included; "n/a" is allowed only in Codex % and Fix rounds, a run without
Codex; n/a in Claude %, My minutes or starting tokens counts as skipped) is skipped, never guessed, and reported once per
cell in one "SKIPPED <count> ..." line naming "<run>/<column>", logged in alarms.md as "skipped-cell".
"""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("harvest_check", ROOT / "scripts" / "harvest_check.py")
hc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hc)

RUNS_HEADER = (
    "| Date | Run | Task | Models + effort | Claude % (session, weekly: before → after) | Codex % (5h, weekly) "
    "| Fix rounds | Vibe reviews | My minutes | Result |\n|---|---|---|---|---|---|---|---|---|---|\n"
)


def run_row(run, claude="S 0→10, W 1→2", codex="5h 0→10, W 1→2", fixes="1", minutes="10"):
    return f"| 2026-12-05 | {run} | t | m | {claude} | {codex} | {fixes} | 1 | {minutes} | ok |\n"


def project(tmp_path, rows="", sessions="", promotions="", false_alarms="", paused=""):
    learning = tmp_path / "docs" / "learning"
    learning.mkdir(parents=True)
    usage = (
        "# Usage\n\n"
        + RUNS_HEADER
        + rows
        + "\n## Sessions\n\n| Date | Session | Starting overhead (tokens) | Source |\n"
    )
    (tmp_path / "docs" / "USAGE.md").write_text(
        usage + "|---|---|---|---|\n" + sessions, encoding="utf-8", newline="\n"
    )
    (learning / "process.md").write_text(
        "# Process\n\n## Promotions\n\n| Date | Name | Before → after | Expected effect | Measure | Status |\n"
        "|---|---|---|---|---|---|\n" + promotions,
        encoding="utf-8",
        newline="\n",
    )
    (learning / "dot.md").write_text(
        "# Dot\n\n| Review date | Suggestions made / accepted | Resumes | Relays | Mistakes |\n|---|---|---|---|---|\n"
        "\n## False alarms\n\n| Date | Alarm | Subject | Why false |\n|---|---|---|---|\n"
        + false_alarms
        + "\n## Paused checks\n\n| Check | Paused on | Watch alarm | Reconsider at |\n|---|---|---|---|\n"
        + paused,
        encoding="utf-8",
        newline="\n",
    )
    return tmp_path


def alarms(lines, prefix="ALARM "):
    return [line[len(prefix) :].split(":")[0] for line in lines if line.startswith(prefix)]


def test_quiet_project(tmp_path):
    root = project(tmp_path, rows=run_row("r1") + run_row("r2") + run_row("r3", minutes="9"))
    assert hc.check(root, "2026-12-06") == []


@pytest.mark.parametrize(
    "last,expected",
    [("S 0→15, W 1→2", []), ("S 0→16, W 1→2", ["usage-claude"])],
)
def test_claude_usage_over_half_more_than_the_median(tmp_path, last, expected):
    rows = run_row("r1") + run_row("r2", claude="S 0→12, W 1→2") + run_row("r3", claude="S 0→8, W 1→2")
    root = project(tmp_path, rows=rows + run_row("r4", claude=last))
    assert alarms(hc.check(root, "2026-12-06")) == expected


@pytest.mark.parametrize("last,expected", [("T 150M", []), ("T 151M", ["usage-claude"])])
def test_claude_tokens_over_half_more_than_the_median(tmp_path, last, expected):
    rows = run_row("r1", claude="T 100M") + run_row("r2", claude="T 120M") + run_row("r3", claude="T 80M")
    root = project(tmp_path, rows=rows + run_row("r4", claude=last))
    assert alarms(hc.check(root, "2026-12-06")) == expected


@pytest.mark.parametrize(
    "last,expected", [("T 1500k", []), ("T 1600k", ["usage-claude"]), ("T 1600000", ["usage-claude"])]
)
def test_token_units(tmp_path, last, expected):
    root = project(tmp_path, rows=run_row("r1", claude="T 1M") + run_row("r2", claude=last))
    assert alarms(hc.check(root, "2026-12-06")) == expected


def test_percent_and_token_runs_are_not_compared(tmp_path):
    rows = run_row("r1") + run_row("r2", claude="T 5M")
    assert alarms(hc.check(project(tmp_path, rows=rows), "2026-12-06")) == []
    rows += run_row("r3", claude="T 8M")
    lines = hc.check(project(tmp_path / "again", rows=rows), "2026-12-06")
    assert alarms(lines) == ["usage-claude"] and "r3: T usage" in lines[0]


def test_token_cell_with_free_text_is_valid(tmp_path):
    root = project(tmp_path, rows=run_row("r1", claude="T 139.2M (out 568k), €4.18"))
    assert hc.check(root, "2026-12-06") == []


@pytest.mark.parametrize("cell", ["T lots", "tokens 139M", "T139.2Mx"])
def test_malformed_token_cell_is_skipped(tmp_path, cell):
    lines = hc.check(project(tmp_path, rows=run_row("r1", claude=cell)), "2026-12-06")
    assert alarms(lines) == [] and "r1/Claude %" in skipped(lines)[0]


def test_weekly_part_is_optional(tmp_path):
    rows = run_row("r1") + run_row("r2", claude="S 0→99", codex="5h 0→99 (est.), W ?→44")
    lines = hc.check(project(tmp_path, rows=rows), "2026-12-06")
    assert sorted(alarms(lines)) == ["usage-claude", "usage-codex"] and skipped(lines) == []


@pytest.mark.parametrize("claude,codex", [("W 1→2", "5h 0→10"), ("S 0→10", "W 1→2")])
def test_a_weekly_part_alone_is_skipped(tmp_path, claude, codex):
    lines = hc.check(project(tmp_path, rows=run_row("r1", claude=claude, codex=codex)), "2026-12-06")
    (line,) = skipped(lines)
    assert line.startswith("SKIPPED 1 ")


def test_codex_usage(tmp_path):
    root = project(tmp_path, rows=run_row("r1") + run_row("r2", codex="5h 40→60, W 1→2"))
    assert alarms(hc.check(root, "2026-12-06")) == ["usage-codex"]


@pytest.mark.parametrize("fixes,expected", [("c1 2, c2 1", []), ("c1 2, c2 3", ["fix-rounds"]), ("3", ["fix-rounds"])])
def test_fix_rounds(tmp_path, fixes, expected):
    root = project(tmp_path, rows=run_row("r1", fixes=fixes))
    assert alarms(hc.check(root, "2026-12-06")) == expected


@pytest.mark.parametrize("tokens,expected", [("20000", []), ("20,001", ["start-tokens"])])
def test_start_tokens(tmp_path, tokens, expected):
    root = project(tmp_path, sessions=f"| 2026-12-05 | s1 | {tokens} | context |\n")
    assert alarms(hc.check(root, "2026-12-06")) == expected


@pytest.mark.parametrize("minutes,expected", [(("5", "6", "7"), ["my-minutes"]), (("5", "6", "6"), [])])
def test_my_minutes_up_twice(tmp_path, minutes, expected):
    rows = "".join(run_row(f"r{i}", minutes=m) for i, m in enumerate(minutes))
    assert alarms(hc.check(project(tmp_path, rows=rows), "2026-12-06")) == expected


@pytest.mark.parametrize("status,expected", [("worse", ["promotion"]), ("worse, reverted", []), ("better", [])])
def test_promotion_made_worse(tmp_path, status, expected):
    root = project(tmp_path, promotions=f"| 2026-12-05 | p | a → b | e | m | {status} |\n")
    assert alarms(hc.check(root, "2026-12-06")) == expected


def test_each_alarm_shows_once_and_is_logged(tmp_path):
    root = project(tmp_path, rows=run_row("r1", fixes="3"))
    assert alarms(hc.check(root, "2026-12-06")) == ["fix-rounds"]
    assert alarms(hc.check(root, "2026-12-07")) == []
    log = (root / "docs" / "learning" / "alarms.md").read_text(encoding="utf-8")
    assert log.count("| fix-rounds |") == 1


def test_dry_run_writes_nothing(tmp_path):
    root = project(tmp_path, rows=run_row("r1", fixes="3"))
    assert alarms(hc.check(root, "2026-12-06", write=False)) == ["fix-rounds"]
    assert not (root / "docs" / "learning" / "alarms.md").exists()


def test_mostly_false_alarm_is_flagged_once(tmp_path):
    rows = run_row("r1", fixes="3") + run_row("r2", fixes="4")
    false = "| 2026-12-06 | fix-rounds | r1/run | planned |\n| 2026-12-06 | fix-rounds | r2/run | planned |\n"
    root = project(tmp_path, rows=rows, false_alarms=false)
    first = hc.check(root, "2026-12-06")
    assert alarms(first, "REVIEW ") == ["fix-rounds"]
    assert alarms(hc.check(root, "2026-12-07"), "REVIEW ") == []


def test_half_false_is_not_flagged(tmp_path):
    rows = run_row("r1", fixes="3") + run_row("r2", fixes="4")
    root = project(tmp_path, rows=rows, false_alarms="| 2026-12-06 | fix-rounds | r1/run | planned |\n")
    assert alarms(hc.check(root, "2026-12-06"), "REVIEW ") == []


def test_paused_check_needs_an_existing_watch_alarm(tmp_path):
    root = project(tmp_path, paused="| Expertise files | 2026-12-06 | no-such-alarm | review 4 |\n")
    assert any(line.startswith("ERROR paused check 'Expertise files'") for line in hc.check(root, "2026-12-06"))


def test_paused_check_goes_back_to_dot_when_its_alarm_fires(tmp_path):
    root = project(
        tmp_path, rows=run_row("r1", fixes="3"), paused="| Fix-round review | 2026-12-06 | fix-rounds | review 4 |\n"
    )
    assert "BACK TO DOT: check 'Fix-round review' (its watch alarm 'fix-rounds' fired)" in hc.check(root, "2026-12-06")


def skipped(lines):
    return [line for line in lines if line.startswith("SKIPPED ")]


def test_unparsable_cells_are_skipped_and_reported(tmp_path):
    rows = run_row("r1", claude="not measured", codex="?", fixes="3 rounds", minutes="about ten")
    lines = hc.check(project(tmp_path, rows=rows), "2026-12-06")
    assert alarms(lines) == []
    (line,) = skipped(lines)
    assert line.startswith("SKIPPED 4 ")
    for column in ("Claude %", "Codex %", "Fix rounds", "My minutes"):
        assert f"r1/{column}" in line


def test_skipped_cells_are_reported_once_and_logged(tmp_path):
    root = project(tmp_path, rows=run_row("r1", minutes=""))
    assert len(skipped(hc.check(root, "2026-12-06"))) == 1
    assert skipped(hc.check(root, "2026-12-07")) == []
    log = (root / "docs" / "learning" / "alarms.md").read_text(encoding="utf-8")
    assert log.count("| skipped-cell |") == 1


def test_a_half_parsable_cell_is_skipped(tmp_path):
    root = project(tmp_path, rows=run_row("r1", fixes="c1 3, c2 x"))
    lines = hc.check(root, "2026-12-06")
    assert alarms(lines) == [] and "r1/Fix rounds" in skipped(lines)[0]


def test_not_applicable_only_for_runs_without_codex(tmp_path):
    root = project(tmp_path, rows=run_row("r1", codex="n/a", fixes="n/a", minutes="0"))
    assert hc.check(root, "2026-12-06") == []


def test_not_applicable_elsewhere_is_skipped(tmp_path):
    rows = run_row("r1", claude="n/a", minutes="n/a")
    root = project(tmp_path, rows=rows, sessions="| 2026-12-05 | s1 | n/a | context |\n")
    (line,) = skipped(hc.check(root, "2026-12-06"))
    assert line.startswith("SKIPPED 3 ")
    for subject in ("r1/Claude %", "r1/My minutes", "s1/Starting overhead"):
        assert subject in line


def test_session_tokens_cell_is_checked(tmp_path):
    root = project(tmp_path, sessions="| 2026-12-05 | s1 | about 30k | context |\n")
    lines = hc.check(root, "2026-12-06")
    assert alarms(lines) == [] and "s1/Starting overhead" in skipped(lines)[0]
