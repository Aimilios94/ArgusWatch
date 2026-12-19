import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import brief_locked_table, launch_task, task_state

HEADING = "## Locked tests touching the changed files"
NO_HITS = "No locked tests touch the changed files.\n"
TABLE = "| locked test file | names | stays passing or replaced |\n|---|---|---|\n"
ROW_ONE = "| `checks/locked/nested/test_import.py` | `scripts/plan_tool.py` |"
ROW_TWO = "| `checks/locked/test_literal.py` | `MAP.md`, `scripts/plan_tool.py` |"
PROSE = "Change `scripts/plan_tool.py`, `MAP.md` and `scripts/other.py`.\n"
ROWS = ROW_ONE + " stays passing |\n" + ROW_TWO + " replaced by `checks/proposed/example/test_plan.py` |\n"
COMPLETE = f"{PROSE}\n{HEADING}\n\n{TABLE}{ROWS}"
REFUSAL = "Brief requires a complete 'Locked tests touching the changed files' section.\n"
UNREADABLE = "Task trial: a run record is unreadable; cannot confirm the name is free. Use a new task name.\n"
HEAD = "a" * 40
SUMMARY = b"""Asked: Run a generated test.
Done: Ran the test.
Result: Passed.
Open items: None.
## Usage
- Mode: normal
- Planner: unknown
- Claude: unknown
- Codex: unknown
- Elapsed: unknown
- Claude usage: unknown
- Codex usage: unknown
- Fix rounds: 0
- Vibe reviews: 0
"""


def write(root, relative, body):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8", newline="\n")
    return path


def symlink(path, target):
    try:
        path.symlink_to(target, target_is_directory=target.is_dir())
    except (OSError, NotImplementedError):
        pytest.skip("symlink creation unavailable")


@pytest.fixture
def locked(tmp_path):
    write(tmp_path, "MAP.md", "Generated map.\n")
    write(tmp_path, "checks/locked/nested/test_import.py", "from scripts import (\n    plan_tool as tool,\n)\n")
    write(tmp_path, "checks/locked/test_literal.py", 'FILES = ("plan_tool.py", "MAP.md")\n')
    write(tmp_path, "checks/locked/test_near_match.py", 'FILES = ("other.py.bak", "not-other.py")\n')
    write(tmp_path, "checks/elsewhere/test_other.py", 'FILE = "other.py"\n')
    write(tmp_path, "checks/locked/nested/helper.py", 'FILE = "other.py"\n')
    return tmp_path


def snapshot(folder):
    return {
        path.relative_to(folder): (path.read_bytes(), path.stat().st_mtime_ns) if path.is_file() else None
        for path in folder.rglob("*")
    }


def test_table_output_and_locked_files_unchanged(locked, capsys):
    path = write(locked, "brief.md", COMPLETE + "\n## Notes\n```md\n`scripts/near_match.py`\n```\n")
    before = snapshot(locked / "checks/locked")
    assert brief_locked_table.main([str(path)], root=locked) == 0
    assert capsys.readouterr() == (TABLE + ROW_ONE + " |\n" + ROW_TWO + " |\n", "")
    assert snapshot(locked / "checks/locked") == before


def test_paths_in_other_sections_and_extensionless_files(locked, capsys):
    write(locked, "Dockerfile", "FROM scratch\n")
    write(locked, "checks/locked/build_test.py", 'NAME = "Dockerfile"\n')
    brief = write(locked, "brief.md", COMPLETE + "\n## Notes\nAlso change `Dockerfile`.\n")
    assert brief_locked_table.main([str(brief)], root=locked) == 0
    expected = TABLE + "| `checks/locked/build_test.py` | `Dockerfile` | |\n" + ROW_ONE + " |\n" + ROW_TWO + " |\n"
    assert capsys.readouterr() == (expected, "")


@pytest.mark.parametrize("body", ["Change `scripts/other.py`.\n", "No paths.\n"])
def test_no_hits(locked, capsys, body):
    path = write(locked, "brief.md", body)
    assert brief_locked_table.main([str(path)], root=locked) == 0
    assert capsys.readouterr() == (NO_HITS, "")


def test_import_forms(locked, capsys):
    write(locked, "checks/locked/test_dotted.py", "import scripts.other as alias\n")
    write(locked, "checks/locked/test_from.py", "from scripts.other import helper\n")
    path = write(locked, "brief.md", "Change `./scripts/other.py` and `scripts/other.py`.\n")
    assert brief_locked_table.main([str(path)], root=locked) == 0
    assert capsys.readouterr() == (
        TABLE
        + "| `checks/locked/test_dotted.py` | `scripts/other.py` | |\n"
        + "| `checks/locked/test_from.py` | `scripts/other.py` | |\n",
        "",
    )


def test_unreadable_brief_refuses_without_echo(locked, capsys):
    assert brief_locked_table.main([str(locked / "missing.md")], root=locked) == 1
    assert capsys.readouterr() == ("", "Could not read the brief or locked tests.\n")


def test_invalid_arguments_refused_without_echo(locked, capsys):
    with pytest.raises(SystemExit) as error:
        brief_locked_table.main(["--private-input", "brief.md"], root=locked)
    assert error.value.code == 2
    assert capsys.readouterr() == ("", "Invalid locked-test table arguments. Use --help.\n")


@pytest.fixture
def rig(locked, monkeypatch):
    clone = locked / "clone"
    records = locked / "runs/task-launcher"
    state = SimpleNamespace(head=HEAD, turns=0, status="exited")
    monkeypatch.setattr(launch_task.session_host, "check_clone", lambda _: None)
    monkeypatch.setattr(launch_task, "container_env", dict)
    monkeypatch.setattr(launch_task.github_base, "refresh", lambda *_: None)
    monkeypatch.setattr(launch_task, "checkout", lambda _: ("feat/brief", state.head, ""))
    monkeypatch.setattr(launch_task, "approved_checkout", lambda *_, **__: HEAD)
    monkeypatch.setattr(launch_task, "service_identity", lambda *_: ("daemon", "c" * 64))
    monkeypatch.setattr(launch_task, "preflight", lambda *_: None)
    monkeypatch.setattr(launch_task, "prompt_text", lambda *_, **__: b"prompt")

    def stream(*_):
        state.turns += 1
        record = task_state.Record.load(records)
        path = clone / "runs" / record.data["clone_run"] / "summary.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(SUMMARY)
        stamp = record.data["summary_since_ns"] + 2_000_000_000
        os.utime(path, ns=(stamp, stamp))

    def inspect(*_, stop=False):
        quota = state.status == "quota"
        return {
            "status": "exited" if quota else state.status,
            "exit": 1 if quota or state.status != "exited" else 0,
            "quota": quota,
            "session": "10000000-0000-4000-8000-000000000001" if quota else None,
        }

    monkeypatch.setattr(launch_task, "stream_turn", stream)
    monkeypatch.setattr(launch_task, "inspect_process", inspect)

    def run(*flags, task="trial", brief="docs/plans/brief.md"):
        profile = [
            "--task",
            task,
            "--brief",
            brief,
            "--branch",
            "feat/brief",
            "--head",
            state.head,
            "--model",
            "test-model",
            "--effort",
            "medium",
            "--deadline",
            "60",
        ]
        return launch_task.main([*profile, *flags], root=locked, clone=clone, gate=locked / "gate")

    state.run = run
    state.root = locked
    state.records = records
    state.active = lambda: task_state.Record.load(records)
    return state


@pytest.mark.parametrize(
    ("body", "present"),
    [
        (PROSE, False),
        (PROSE + "\n```md\n" + HEADING + "\n" + TABLE + ROWS + "```\n", False),
        (COMPLETE.replace(ROW_ONE + " stays passing |\n", ""), True),
        (COMPLETE.replace("stays passing |", " |"), True),
        (COMPLETE.replace("stays passing |", "should pass |"), True),
        (COMPLETE.replace("checks/proposed/example", "checks/proposed/../locked"), True),
        (COMPLETE.replace("checks/proposed/example", "checks/locked/example"), True),
        (COMPLETE.replace("`MAP.md`, ", ""), True),
        (COMPLETE.replace("|---|---|---|", "| --- | --- |"), True),
        (COMPLETE + ROW_ONE + " |\n", True),
        (COMPLETE + ROW_ONE + " stays passing |\n", True),
    ],
)
def test_invalid_brief_refused_and_recorded(rig, capsys, body, present):
    write(rig.root, "docs/plans/brief.md", body)
    assert rig.run() == 1
    assert capsys.readouterr() == ("", REFUSAL)
    assert rig.turns == 0
    assert rig.active() is None
    [path] = rig.records.glob("*/state.json")
    evidence = json.loads(path.read_bytes())
    assert evidence["status"] == "brief refused"
    assert evidence["brief_locked_hit_count"] == 2
    assert evidence["brief_locked_section_present"] is present


@pytest.mark.parametrize(
    ("body", "count"),
    [
        (COMPLETE, 2),
        (COMPLETE.replace("`checks/proposed/example/test_plan.py`", "checks/proposed/example/test_plan.py"), 2),
        (f"No paths.\n\n{HEADING}\n\n{NO_HITS}", 0),
        (f"No paths.\n\n{HEADING}\n\n{TABLE}", 0),
    ],
)
def test_complete_brief_launches(rig, capsys, body, count):
    write(rig.root, "docs/plans/brief.md", body)
    assert rig.run() == 0
    assert capsys.readouterr().err == ""
    record = rig.active()
    assert record.data["status"] == "completed"
    assert record.data["brief_locked_hit_count"] == count
    assert record.data["brief_locked_section_present"] is True
    assert rig.turns == 1


def test_plan_brief_validation_uses_resolved_spellings(rig, capsys):
    plan = write(rig.root, "docs/plans/brief.md", PROSE)
    (plan.parent / "drafts").mkdir()
    spellings = [
        "docs/plans/brief.md",
        str(plan),
        "./docs/./plans/brief.md",
        "docs/plans/drafts/../brief.md",
    ]
    for spelling in spellings:
        assert rig.run(brief=spelling) == 1
        assert capsys.readouterr() == ("", REFUSAL)
    assert rig.turns == 0

    write(rig.root, "fixture/approved.md", "Implement the task.\n")
    assert rig.run(brief="fixture/approved.md") == 0
    assert "brief_locked_hit_count" not in rig.active().data
    assert rig.turns == 1


def test_mixed_case_windows_plan_brief_is_checked(rig, capsys):
    write(rig.root, "docs/plans/brief.md", PROSE)
    if not (rig.root / "DoCs/PlAnS/BrIeF.MD").is_file():
        pytest.skip("filesystem is case-sensitive")
    assert rig.run(brief="DoCs/PlAnS/BrIeF.MD") == 1
    assert capsys.readouterr() == ("", REFUSAL)
    assert rig.turns == 0


def test_plan_and_brief_symlink_targets_are_resolved(rig, capsys):
    plan = write(rig.root, "approved/brief.md", PROSE)
    (rig.root / "docs").mkdir()
    symlink(rig.root / "docs/plans", plan.parent)
    symlink(rig.root / "alias.md", plan)
    for spelling in ("approved/brief.md", "docs/plans/brief.md", "alias.md"):
        assert rig.run(brief=spelling) == 1
        assert capsys.readouterr() == ("", REFUSAL)
    plan.write_text(COMPLETE, encoding="utf-8", newline="\n")
    assert rig.run(brief="alias.md") == 0
    assert rig.turns == 1


def test_corrected_brief_launches_after_head_changes(rig):
    write(rig.root, "docs/plans/brief.md", PROSE)
    assert rig.run() == 1
    rig.head = "b" * 40
    write(rig.root, "docs/plans/brief.md", COMPLETE)
    assert rig.run() == 0
    assert rig.active().data["head"] == "b" * 40


def test_unreadable_locked_test_refuses_without_echo(rig, capsys):
    write(rig.root, "docs/plans/brief.md", COMPLETE)
    write(rig.root, "checks/locked/test_bad.py", "source_with_unsupported_syntax (!)\n")
    assert rig.run() == 1
    assert capsys.readouterr() == ("", "Could not read the locked tests for brief validation.\n")
    assert rig.turns == 0


@pytest.mark.parametrize("later_task", [False, True])
def test_completed_name_refused(rig, capsys, later_task):
    write(rig.root, "approved.md", PROSE)
    assert rig.run(brief="approved.md") == 0
    record = rig.active()
    if later_task:
        assert rig.run(task="later", brief="approved.md") == 0
    capsys.readouterr()
    assert rig.run(brief="approved.md") == 1
    assert capsys.readouterr() == (
        "",
        f"Task trial already completed (run {record.data['run_id']}). Use a new task name.\n",
    )
    assert rig.turns == (2 if later_task else 1)


@pytest.mark.parametrize("damage", ["truncated", "missing status", "wrong status type", "bad run ID", "missing task"])
def test_corrupt_completed_record_reserves_name(rig, capsys, damage):
    write(rig.root, "approved.md", PROSE)
    assert rig.run(brief="approved.md") == 0
    record = rig.active()
    assert rig.run(task="later", brief="approved.md") == 0
    if damage == "truncated":
        body = json.dumps(record.data)[:-1]
    else:
        data = record.data.copy()
        if damage == "wrong status type":
            data["status"] = None
        elif damage == "bad run ID":
            data["run_id"] = "broken"
        else:
            data.pop("status" if damage == "missing status" else "task")
        body = json.dumps(data)
    write(record.path, "state.json", body)
    capsys.readouterr()
    assert rig.run(brief="approved.md") == 1
    assert capsys.readouterr() == ("", UNREADABLE)
    assert rig.turns == 2
    assert rig.active().data["task"] == "later"


@pytest.mark.parametrize(
    "body", [None, "{\n", '{"nested":{"task":"other"},"broken":', '["task", "other"]', 'X"task":"other","status":']
)
def test_unknown_record_identity_refuses_with_clear_diagnostic(rig, capsys, body):
    write(rig.root, "approved.md", PROSE)
    record = rig.records / ("0" * 32)
    record.mkdir(parents=True)
    if body is not None:
        write(record, "state.json", body)
    assert rig.run(brief="approved.md") == 1
    assert capsys.readouterr() == ("", UNREADABLE)
    assert rig.turns == 0


@pytest.mark.parametrize(
    "body",
    [
        '{"run_id":"' + "0" * 32 + '","task":"other","status":',
        '{"task":"other","status":"completed","run_id":"broken"}',
        '{"clone_run":"2026-12-19T1232_other-' + "0" * 32 + '","status":',
    ],
)
def test_unreadable_history_with_different_task_allows_launch(rig, capsys, body):
    write(rig.root, "approved.md", PROSE)
    record = rig.records / ("0" * 32)
    write(record, "state.json", body)
    assert rig.run(brief="approved.md") == 0
    assert capsys.readouterr().err == ""
    assert rig.turns == 1
    conflicting = '{"nested":{"task":"other"},"task":"new-task","status":'
    write(record, "state.json", conflicting)
    assert rig.run(task="new-task", brief="approved.md") == 1
    assert capsys.readouterr() == ("", UNREADABLE.replace("Task trial", "Task new-task"))
    assert rig.turns == 1


def test_symlinked_locked_test_requires_its_own_disposition(rig, capsys):
    link = rig.root / "checks/locked/test_alias.py"
    symlink(link, rig.root / "checks/locked/test_literal.py")
    brief = write(rig.root, "docs/plans/brief.md", COMPLETE)
    row = "| `checks/locked/test_alias.py` | `MAP.md`, `scripts/plan_tool.py` |"
    assert brief_locked_table.main([str(brief)], root=rig.root) == 0
    assert capsys.readouterr() == (TABLE + ROW_ONE + " |\n" + row + " |\n" + ROW_TWO + " |\n", "")
    assert rig.run() == 1
    assert capsys.readouterr() == ("", REFUSAL)
    brief.write_text(COMPLETE + row + " stays passing |\n", encoding="utf-8", newline="\n")
    assert rig.run() == 0
    assert rig.turns == 1


@pytest.mark.parametrize("dangling", [False, True])
def test_unreadable_locked_test_link_requires_disposition(rig, capsys, dangling):
    target = rig.root.parent / f"{rig.root.name}-external-test.py"
    if not dangling:
        target.write_bytes(b"invalid (python\n")
    symlink(rig.root / "checks/locked/test_external.py", target)
    brief = write(rig.root, "docs/plans/brief.md", f"No paths.\n\n{HEADING}\n\n{NO_HITS}")
    row = "| `unreadable: checks/locked/test_external.py` | "
    assert brief_locked_table.main([str(brief)], root=rig.root) == 0
    assert capsys.readouterr() == (TABLE + row + " | |\n", "")
    assert rig.run() == 1
    assert capsys.readouterr() == ("", REFUSAL)
    brief.write_text(f"No paths.\n\n{HEADING}\n\n{TABLE}{row} | |\n", encoding="utf-8", newline="\n")
    assert rig.run() == 1
    assert capsys.readouterr() == ("", REFUSAL)
    brief.write_text(f"No paths.\n\n{HEADING}\n\n{TABLE}{row} | stays passing |\n", encoding="utf-8", newline="\n")
    assert rig.run() == 0
    assert rig.turns == 1


def test_unfinished_and_abandoned_names_follow_existing_recovery(rig, capsys):
    write(rig.root, "docs/plans-old/brief.md", PROSE)
    rig.status = "interrupted"
    assert rig.run(brief="docs/plans-old/brief.md") == 130
    record = rig.active()
    assert record.data["status"] == "interrupted"
    assert "brief_locked_hit_count" not in record.data
    capsys.readouterr()
    assert rig.run(brief="docs/plans-old/brief.md") == 1
    assert capsys.readouterr().err == "Task is unfinished. Use --discard, --discard-and-relaunch or --leave.\n"
    assert launch_task.main(["--discard"], root=rig.root, clone=Path(), gate=Path()) == 0
    rig.status = "exited"
    assert rig.run(brief="docs/plans-old/brief.md") == 0
    assert rig.turns == 2


def test_refused_brief_preserves_paused_attempt_and_resume_uses_approved_brief(rig):
    write(rig.root, "docs/plans/brief.md", COMPLETE)
    rig.status = "quota"
    assert rig.run() == 75
    record = rig.active()
    assert record.data["status"] == "paused by limit"
    write(rig.root, "checks/locked/test_new.py", 'FILE = "plan_tool.py"\n')
    assert rig.run() == 1
    assert rig.active().data == record.data
    rig.status = "exited"
    assert rig.run("--resume") == 0
    assert rig.active().data["status"] == "completed"
    assert rig.active().data["brief_locked_hit_count"] == 2
