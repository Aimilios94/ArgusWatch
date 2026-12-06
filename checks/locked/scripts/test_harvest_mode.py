from scripts import harvest_check


def test_mode_column_preserves_run_alarms_and_start_cap(tmp_path):
    usage = """\
| Date | Run | Claude % | Codex % | Fix rounds | My minutes | Result | Mode |
|------|-----|----------|---------|------------|------------|--------|------|
| 2026-12-01 | first | S 0→10 | n/a | 0 | 1 | ok | normal |
| 2026-12-02 | second | S 0→16 | n/a | 0 | 1 | ok | budget |
| 2026-12-03 | third | S 0→10 | n/a | 0 | 1 | ok | |

## Sessions

| Date | Session | Starting overhead (tokens) | Source |
|------|---------|----------------------------|--------|
| 2026-12-01 | at cap | 20,000 | context |
| 2026-12-02 | over cap | 20,001 | context |
"""
    (tmp_path / "docs/learning").mkdir(parents=True)
    (tmp_path / "docs/USAGE.md").write_text(usage, encoding="utf-8", newline="\n")
    alarms = harvest_check.check(tmp_path, "2026-12-06")
    assert len(alarms) == 2
    assert alarms[0].startswith("ALARM usage-claude: second")
    assert alarms[1].startswith("ALARM start-tokens: 2026-12-02 over cap")
    assert "our part" in alarms[1] and "20,001" in alarms[1]
    assert harvest_check.check(tmp_path, "2026-12-07") == []


def test_run_with_empty_mode_can_trigger_usage_alarm(tmp_path):
    usage = """\
| Date | Run | Claude % | Codex % | Fix rounds | My minutes | Result | Mode |
|------|-----|----------|---------|------------|------------|--------|------|
| 2026-12-01 | baseline | S 0→10 | n/a | 0 | 1 | ok | normal |
| 2026-12-02 | spike | S 0→16 | n/a | 0 | 1 | ok | |
"""
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/USAGE.md").write_text(usage, encoding="utf-8", newline="\n")

    assert harvest_check.check(tmp_path, "2026-12-06", write=False) == [
        "ALARM usage-claude: spike: S usage 16 vs median 10 of earlier runs"
    ]
