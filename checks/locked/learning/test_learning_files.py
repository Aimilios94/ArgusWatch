"""Contract: the learning harvest files (PLAN v2 points 23-27).

docs/learning/{findings,skill-candidates,role-notes,routing,process,approvals,seeds,mcp,dot,alarms}.md and docs/USAGE.md
exist
and stay at most 150 lines; docs/learning/expertise/{codex,reviewer}.md stay at most 40 lines and 3,000 characters.
USAGE.md has one table with the agreed columns (including "My minutes"); process.md has a "HARNESS CHANGES log"
section; approvals.md logs recommendation, decision and outcome; findings.md records who caught each bug.
seeds.md has one row per seeded plan component (component, plan, seeded by, collected in, since, data) with at least
the ten starting components; mcp.md has the per-session columns (calls and errors per tool, fence refusals, cut
results and read_more use, git call time, unused tools); dot.md has the self-report columns and both revert rules (shrink Dot's
review checklist; back to manual resumes) plus the "False alarms" and "Paused checks" tables that
scripts/harvest_check.py reads; alarms.md has the alarm log table.
"""

from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
LEARNING = ROOT / "docs" / "learning"
HARVEST = [
    "findings.md",
    "skill-candidates.md",
    "role-notes.md",
    "routing.md",
    "process.md",
    "approvals.md",
    "seeds.md",
    "mcp.md",
    "dot.md",
    "alarms.md",
]
SEEDED = [
    "Evals",
    "Model router",
    "Hermes",
    "Context Optimizer",
    "Minos",
    "MCP tools",
    "Orchestrator comparison",
    "Auto-approve",
    "Role cards",
    "Compliance",
    "Dot",
]
EXPERTISE = ["codex.md", "reviewer.md"]
USAGE_COLUMNS = [
    "Date",
    "Run",
    "Task",
    "Models + effort",
    "Claude %",
    "Codex %",
    "Fix rounds",
    "Vibe reviews",
    "My minutes",
    "Result",
]


def lines(path):
    return path.read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize("path", [LEARNING / name for name in HARVEST] + [ROOT / "docs" / "USAGE.md"], ids=str)
def test_harvest_files_capped(path):
    assert path.is_file()
    assert len(lines(path)) <= 150


@pytest.mark.parametrize("name", EXPERTISE)
def test_expertise_files_capped(name):
    text = (LEARNING / "expertise" / name).read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 40 and len(text) <= 3000


def header(path, first):
    return next(line for line in lines(path) if line.startswith("|") and first in line)


def test_usage_columns():
    row = header(ROOT / "docs" / "USAGE.md", "Date")
    for column in USAGE_COLUMNS:
        assert column in row, column


def test_findings_record_the_catcher():
    row = header(LEARNING / "findings.md", "Bug")
    for column in ("Bug", "Type", "Caught by", "Fix"):
        assert column in row


def test_approvals_log():
    row = header(LEARNING / "approvals.md", "Date")
    for column in ("Recommended", "Decision", "Outcome"):
        assert column in row


def test_harness_changes_log():
    assert any(line.startswith("## HARNESS CHANGES log") for line in lines(LEARNING / "process.md"))


def test_seed_map_rows():
    path = LEARNING / "seeds.md"
    row = header(path, "Component")
    for column in ("Component", "Plan", "Seeded by", "Collected in", "Since", "Data"):
        assert column in row, column
    rows = [line for line in lines(path) if line.startswith("|") and not line.startswith(("| Component", "|---"))]
    for component in SEEDED:
        assert any(line.split("|")[1].strip().startswith(component) for line in rows), component
    assert all(len(line.split("|")) == 8 for line in rows), "every row needs all six cells"


def test_dot_self_reports():
    path = LEARNING / "dot.md"
    row = header(path, "Review date")
    for column in ("Suggestions made / accepted", "Resumes done / missed / failed", "Relays", "Mistakes"):
        assert column in row, column
    text = path.read_text(encoding="utf-8")
    assert "shrink Dot's review checklist" in text and "manual resumes" in text
    assert "## False alarms" in text and "## Paused checks" in text
    assert "| Date | Alarm | Subject | Why false |" in text
    assert "| Check | Paused on | Watch alarm | Reconsider at |" in text


def test_alarm_log():
    row = header(LEARNING / "alarms.md", "Date")
    for column in ("Date", "Alarm", "Subject", "Message"):
        assert column in row, column


def test_mcp_summary_columns():
    row = header(LEARNING / "mcp.md", "Date")
    for column in (
        "Calls / errors per tool",
        "Fence refusals",
        "Cut results / read_more",
        "Git call time",
        "Unused tools",
    ):
        assert column in row, column
