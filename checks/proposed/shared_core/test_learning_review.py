"""Approved retirement, Dot review cadence, and lesson cohort accounting."""

import json

import pytest

from scripts import harvest_check, learning_review


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def test_retire_preserves_text(tmp_path):
    source = "docs/learning/role-notes.md"
    dest = "docs/learning/retired.md"
    original = "## note-17\n  indented statement  \nthird line\n"
    active = f"# Active\n\n{original}## Current\nKeep this.\n"
    write(tmp_path, source, active)
    write(
        tmp_path,
        "docs/learning/approvals.md",
        '| today | approval-id=A-17 | yes | Approved. Owner: "Retire docs/learning/role-notes.md note-17" | done |\n',
    )
    args = {
        "source": source,
        "anchor": "note-17",
        "start": 3,
        "end": 5,
        "reason": "Replaced by the shared rule",
        "approval": "A-17",
        "today": "2026-12-13",
        "superseded": "rule-27",
    }
    expected = (
        "RETIRED 2026-12-13: Replaced by the shared rule | source=docs/learning/role-notes.md | id=note-17"
        " | superseded-by=rule-27 | approval=A-17 | " + original
    )
    assert learning_review.retire(tmp_path, **args, write=False) == expected
    assert (tmp_path / source).read_bytes() == active.encode()
    assert not (tmp_path / dest).exists()
    with pytest.raises(ValueError, match="recorded owner approval"):
        learning_review.retire(tmp_path, **(args | {"approval": "A-wrong"}))
    with pytest.raises(ValueError, match="Invalid retirement input"):
        learning_review.retire(tmp_path, **(args | {"reason": ""}))
    with pytest.raises(ValueError, match="learning log cap"):
        learning_review.retire(tmp_path, **(args | {"end": 6}))
    write(tmp_path, dest, "# Retired learning\n" + "\n" * 147)
    with pytest.raises(ValueError, match="learning log cap"):
        learning_review.retire(tmp_path, **args)
    assert (tmp_path / source).read_bytes() == active.encode()
    write(tmp_path, dest, "# Retired learning\n" + "\n" * 146)
    assert learning_review.retire(tmp_path, **args) == expected
    assert len((tmp_path / dest).read_bytes().splitlines()) == 150
    assert (tmp_path / dest).read_bytes().endswith(expected.encode())
    assert (tmp_path / source).read_bytes() == b"# Active\n\n## Current\nKeep this.\n"


def test_fourth_review(tmp_path):
    dot = (
        "| Review date | Suggestions made / accepted | Resumes done / missed / failed | Relays | Mistakes |\n"
        "|---|---|---|---|---|\n"
    )
    for day in range(1, 9):
        dot += f"| 2026-12-{day:02} | 1/1 | 1/0/0 | 0 | 0 |\n"
    dot += "| 2026-12-08 | 1/1 | 1/0/0 | 0 | 0 |\n| 2026-12-09 | | | | |\n"
    write(tmp_path, "docs/learning/dot.md", dot)
    write(tmp_path, "docs/learning/skills.md", "Learning use: 2026-12-03 | docs/learning/skills.md | Self reference\n")
    write(tmp_path, "docs/learning/expertise/codex.md", "Guide\n")
    write(tmp_path, "docs/learning/retired.md", "Archive\n")
    write(
        tmp_path,
        "runs/example/summary.md",
        "Wrote docs/learning/retired.md.\n"
        "Learning review coverage: 2026-12-03\n"
        "Learning use: 2026-12-03 | docs/learning/expertise/codex.md | Kept the shared gate\n"
        "Learning use: 2026-12-03 | docs/learning/expertise/codex.md | Kept the shared gate\n",
    )
    original = {path: path.read_bytes() for path in (tmp_path / "docs/learning").rglob("*.md")}
    for day in (3, 5, 9):
        assert harvest_check.check(tmp_path, "2026-12-13", dot_review=f"2026-12-{day:02}") == []
    fourth = harvest_check.check(tmp_path, "2026-12-13", write=False, dot_review="2026-12-04")
    assert fourth[0] == "DOT REVIEW 4: 2026-12-01, 2026-12-02, 2026-12-03, 2026-12-04"
    assert (
        "DOT USE docs/learning/expertise/codex.md: last 2026-12-03; 1 documented use(s); decisions: Kept the shared gate"
        in fourth
    )
    assert "DOT UNUSED: docs/learning/dot.md, docs/learning/retired.md, docs/learning/skills.md" in fourth
    assert "DOT COVERAGE incomplete: 2026-12-01, 2026-12-02, 2026-12-04" in fourth
    eighth = harvest_check.check(tmp_path, "2026-12-13", dot_review="2026-12-08")
    assert eighth[0] == "DOT REVIEW 8: 2026-12-05, 2026-12-06, 2026-12-07, 2026-12-08"
    assert "DOT USE docs/learning/expertise/codex.md: last 2026-12-03; 0 documented use(s); decisions: none" in eighth
    assert (
        "DOT UNUSED: docs/learning/dot.md, docs/learning/expertise/codex.md, docs/learning/retired.md, docs/learning/skills.md"
        in eighth
    )
    assert {path: path.read_bytes() for path in (tmp_path / "docs/learning").rglob("*.md")} == original


def test_outcomes(tmp_path, capsys):
    report = {
        "version": 1,
        "status": "failed",
        "cohort": ["one", "two", "three"],
        "lessons": [
            {"id": "one", "status": "applied"},
            {"id": "one", "status": "applied"},
            {"id": "two", "status": "pending"},
            {"id": "three", "status": "failed"},
            {"id": "four", "status": "applied"},
        ],
    }
    alarm_header = "| Date | Alarm | Subject | Message |\n|---|---|---|---|\n"
    write(
        tmp_path,
        "docs/learning/alarms.md",
        alarm_header + "| today | lesson-unapplied | two | deferred |\n"
        "| today | lesson-expired | two | expired |\n| today | lesson-expired | three | expired |\n"
        "| today | lesson-evidence-drift | four | stale |\n| today | lesson-expired | five | expired |\n",
    )
    path = tmp_path / "report.json"
    assert harvest_check.check(tmp_path, "2026-12-13", write=False, lesson_report=path) == [
        "ERROR lesson outcomes unavailable: missing or invalid evidence report"
    ]
    assert harvest_check.main(["--root", str(tmp_path), "--dry-run", "--lesson-report", str(path)]) == 1
    assert capsys.readouterr().out == "ERROR lesson outcomes unavailable: missing or invalid evidence report\n"
    write(tmp_path, "report.json", json.dumps(report))
    assert harvest_check.check(tmp_path, "2026-12-13", write=False, lesson_report=path) == [
        "LESSON OUTCOMES total=3, applied=1, applied/total=1/3, reasoned=1, alarmed=2, unresolved=2, resolved=2"
    ]
    assert learning_review.lesson_outcomes({"version": 1, "status": "ok", "lessons": []}, []) == {
        "total": 0,
        "applied": 0,
        "applied/total": "n/a",
        "reasoned": 0,
        "alarmed": 0,
        "unresolved": 0,
        "resolved": 0,
    }
