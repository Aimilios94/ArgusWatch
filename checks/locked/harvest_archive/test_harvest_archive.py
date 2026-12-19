import json

from scripts import harvest_check

TODAY = "2026-12-18"
ALARM_HEADER = "| Date | Alarm | Subject | Message |\n|---|---|---|---|\n"
FINDING_HEADER = "| # | Date | Bug | Type | Caught by | Fix | Status |\n|---|---|---|---|---|---|---|\n"
USAGE_HEADER = "| Date | Run | Claude % | Codex % | Fix rounds | My minutes |\n|---|---|---|---|---|---|\n"


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    return path


def fix_rounds(root, *runs):
    rows = "".join(f"| 2026-12-12 | {run} | S 0→1 | 5h 0→1 | 3 | 0 |\n" for run in runs)
    write(root / "docs/USAGE.md", USAGE_HEADER + rows)


def test_archived_alarm_does_not_fire_again(tmp_path):
    fix_rounds(tmp_path, "old")
    archive_rows = ALARM_HEADER + "| 2026-12-12 | fix-rounds | old/run | old alarm |\n"
    archive = write(tmp_path / "docs/learning/alarms-archive.md", archive_rows)

    assert harvest_check.check(tmp_path, TODAY) == []
    assert archive.read_bytes() == archive_rows.encode()
    assert not archive.with_name("alarms.md").exists()


def test_alarm_absent_from_both_logs_fires_once(tmp_path):
    fix_rounds(tmp_path, "old", "new")
    archive = write(
        tmp_path / "docs/learning/alarms-archive.md",
        ALARM_HEADER + "| 2026-12-12 | fix-rounds | old/run | old alarm |\n",
    )

    assert harvest_check.check(tmp_path, TODAY) == ["ALARM fix-rounds: new: run needed 3 fix rounds"]
    assert harvest_check.check(tmp_path, "2026-12-19") == []
    assert archive.with_name("alarms.md").read_text(encoding="utf-8").splitlines()[-1] == (
        "| 2026-12-18 | fix-rounds | new/run | new: run needed 3 fix rounds |"
    )


def test_missing_archives_are_empty_independently(tmp_path):
    fix_rounds(tmp_path, "old")
    assert harvest_check.check(tmp_path, TODAY, write=False) == ["ALARM fix-rounds: old: run needed 3 fix rounds"]

    archive = write(
        tmp_path / "docs/learning/alarms-archive.md",
        ALARM_HEADER + "| 2026-12-12 | fix-rounds | old/run | old alarm |\n",
    )
    assert harvest_check.check(tmp_path, TODAY, write=False) == []

    archive.unlink()
    write(
        archive.with_name("findings-archive.md"),
        FINDING_HEADER
        + "".join(f"| {i} | 2026-12-12 | bug | recovery | test | change | confirmed |\n" for i in (1, 2, 3)),
    )
    assert harvest_check.check(tmp_path, TODAY, write=False) == [
        "ALARM fix-rounds: old: run needed 3 fix rounds",
        "ALARM recurring-bug: recovery: 3 confirmed findings (1, 2, 3); propose a regression or hook",
    ]


def test_lesson_alarm_is_deduplicated_across_logs(tmp_path):
    learning = tmp_path / "docs/learning"
    archived = ALARM_HEADER + "| 2026-12-12 | lesson-expired | old | past review date |\n"
    archive = write(learning / "alarms-archive.md", archived)
    active = write(
        learning / "alarms.md", ALARM_HEADER + "| 2026-12-17 | lesson-expired | recent | past review date |\n"
    )

    assert harvest_check.record_lesson_alarms(
        tmp_path,
        TODAY,
        [
            ("lesson-expired", "old", "old expired"),
            ("lesson-expired", "recent", "recent expired"),
            ("lesson-expired", "new", "new expired"),
        ],
    ) == ["ALARM lesson-expired: new expired"]
    assert active.read_text(encoding="utf-8").splitlines()[2:] == [
        "| 2026-12-17 | lesson-expired | recent | past review date |",
        "| 2026-12-18 | lesson-expired | new | new expired |",
    ]
    assert archive.read_bytes() == archived.encode()


def test_archived_lesson_alarms_feed_outcomes_and_reserve_budget(tmp_path):
    fix_rounds(tmp_path, "one", "two", "three")
    write(
        tmp_path / "docs/learning/alarms-archive.md",
        ALARM_HEADER
        + "| 2026-12-12 | lesson-expired | repaired | expired |\n"
        + "| 2026-12-18 | lesson-expired | overdue | expired |\n",
    )
    report = write(
        tmp_path / "report.json",
        json.dumps(
            {
                "version": 1,
                "status": "failed",
                "lessons": [{"id": "repaired", "status": "applied"}, {"id": "overdue", "status": "failed"}],
            }
        ),
    )

    assert harvest_check.check(tmp_path, TODAY, lesson_report=report) == [
        "ALARM fix-rounds: one: run needed 3 fix rounds",
        "ALARM fix-rounds: two: run needed 3 fix rounds",
        "ALARM fix-rounds: three: run needed 3 fix rounds",
        "REVIEW alarms.md: log cap; retain pending entries in the run summary for approved archival",
        "PENDING | 2026-12-18 | fix-rounds | three/run | three: run needed 3 fix rounds |",
        "LESSON OUTCOMES total=2, applied=1, applied/total=1/2, reasoned=0, alarmed=2, unresolved=1, resolved=1",
    ]
    active = tmp_path / "docs/learning/alarms.md"
    assert active.read_text(encoding="utf-8").splitlines()[-2:] == [
        "| 2026-12-18 | fix-rounds | one/run | one: run needed 3 fix rounds |",
        "| 2026-12-18 | fix-rounds | two/run | two: run needed 3 fix rounds |",
    ]


def test_recurring_findings_keep_their_subject_when_old_rows_move(tmp_path):
    learning = tmp_path / "docs/learning"
    rows = [f"| {i} | 2026-12-12 | bug | recovery | test | change | confirmed |\n" for i in (1, 2, 3)]
    findings = write(learning / "findings.md", FINDING_HEADER + rows[2])
    archive = write(learning / "findings-archive.md", FINDING_HEADER + "".join(rows[:2]))
    expected = "ALARM recurring-bug: recovery: 3 confirmed findings (1, 2, 3); propose a regression or hook"
    assert harvest_check.check(tmp_path, TODAY, write=False) == [expected]

    write(findings, FINDING_HEADER + "".join(rows))
    archive.unlink()
    assert harvest_check.check(tmp_path, TODAY) == [expected]

    write(archive, FINDING_HEADER + "".join(rows[:2]))
    write(findings, FINDING_HEADER + rows[2])
    (learning / "alarms.md").rename(learning / "alarms-archive.md")
    assert harvest_check.check(tmp_path, "2026-12-19") == []
    assert not (learning / "alarms.md").exists()


def test_archive_rows_leave_room_up_to_active_log_cap(tmp_path):
    fix_rounds(tmp_path, "old", "first", "second")
    archived = (
        ALARM_HEADER
        + "| 2026-12-12 | fix-rounds | old/run | old alarm |\n"
        + "".join(f"| 2026-12-12 | fix-rounds | archived-{i}/run | old alarm |\n" for i in range(150))
    )
    archive = write(tmp_path / "docs/learning/alarms-archive.md", archived)
    original = ALARM_HEADER + "".join(
        f"| 2026-12-17 | fix-rounds | active-{i}/run | recent alarm |\n" for i in range(147)
    )
    active = write(archive.with_name("alarms.md"), original)

    assert harvest_check.check(tmp_path, TODAY) == [
        "ALARM fix-rounds: first: run needed 3 fix rounds",
        "ALARM fix-rounds: second: run needed 3 fix rounds",
        "REVIEW alarms.md: log cap; retain pending entries in the run summary for approved archival",
        "PENDING | 2026-12-18 | fix-rounds | second/run | second: run needed 3 fix rounds |",
    ]
    assert active.read_text(encoding="utf-8") == (
        original + "| 2026-12-18 | fix-rounds | first/run | first: run needed 3 fix rounds |\n"
    )
    assert len(active.read_bytes().splitlines()) == 150
    assert archive.read_bytes() == archived.encode()
