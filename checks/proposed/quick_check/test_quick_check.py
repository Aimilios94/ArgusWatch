"""Contract tests for the main-checkout quick check and local stage log."""

import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta

import pytest

from scripts import quick_check

BASE = "refs/remotes/github/master"
FOOTER = "Quick check only: the full gate per PR still runs."
START = datetime(2026, 12, 18, 22, 30, tzinfo=UTC)


def git(repo, *args):
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def put(repo, path, text="pass\n"):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8", newline="\n")
    return file


def commit(repo):
    git(repo, "add", "--all")
    git(repo, "commit", "-m", "Fixture")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-b", "feat/quick")
    git(tmp_path, "config", "user.name", "Quick Check Test")
    git(tmp_path, "config", "user.email", "quick-check@example.invalid")
    git(tmp_path, "config", "commit.gpgsign", "false")
    put(tmp_path, ".gitignore", "runs/\nignored.py\n")
    git(tmp_path, "update-ref", BASE, commit(tmp_path))
    return tmp_path


@pytest.fixture
def session(repo):
    return repo / "runs/session"


@pytest.fixture
def clock(monkeypatch):
    def set_time(seconds):
        monkeypatch.setattr(quick_check, "now", lambda: START + timedelta(seconds=seconds))

    set_time(0)
    return set_time


@pytest.fixture
def tools_run(monkeypatch):
    calls = []
    results = {}

    def run(root, command):
        calls.append((root, command))
        return results.get(command[2], 0)

    monkeypatch.setattr(quick_check, "run_tool", run)
    return calls, results


def record(stage="review", seconds=5, branch="feat/quick"):
    return {
        "date": "2026-12-18T22:30:00+00:00",
        "branch": branch,
        "head": "a" * 40,
        "stage": stage,
        "seconds": seconds,
        "result": "completed",
    }


def records(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def check_args(*paths):
    lint = [sys.executable, "-m", "ruff", "check"]
    test = [sys.executable, "-m", "pytest", "--", *(f"./{path}" for path in paths)]
    return [lint, test] if paths else [lint]


def test_selects_all_layers_and_coverage(repo):
    before = ("staged", "unstaged", "old_name", "deleted", "plain_old", "reverted")
    for name in before:
        put(repo, f"app/{name}.py", f"def answer():\n    return {name!r}\n")
    put(repo, "checks/test_committed_variant.py")
    put(repo, "checks/inner/test_staged_variant.py")
    put(repo, "checks/inner/test_word.py", "from app.unstaged import thing\n")
    put(repo, "checks/inner/coverage_test.py", "PATH = 'app/new file.py'\n")
    put(repo, "checks/test_renamed_behavior.py")
    put(repo, "checks/test_plain_new.py")
    put(repo, "checks/test_deleted_reference.py", "LEGACY = 'app/deleted.py'\n")
    put(repo, "checks/test_reverted.py")
    put(repo, "checks/test_old_name.py")
    put(repo, "checks/test_plain_old.py")
    put(repo, "checks/test_ignored.py")
    put(repo, "checks/test_removed_test.py", "REMOVED = True\n")
    git(repo, "update-ref", BASE, commit(repo))

    put(repo, "app/committed.py")
    commit(repo)
    put(repo, "app/staged.py", "new = 1\n")
    put(repo, "app/reverted.py", "new = 1\n")
    git(repo, "add", "--", "app/staged.py", "app/reverted.py")
    put(repo, "app/reverted.py", "def answer():\n    return 'reverted'\n")
    put(repo, "app/unstaged.py", "new = 1\n")
    git(repo, "mv", "app/old_name.py", "app/renamed.py")
    (repo / "app/deleted.py").unlink()
    (repo / "app/plain_old.py").rename(repo / "app/plain_new.py")
    (repo / "checks/test_removed_test.py").unlink()
    put(repo, "app/new file.py")
    put(repo, "ignored.py")
    put(repo, "checks/test_just_changed.py")

    changed = quick_check.changed_paths(repo)
    assert changed == {
        "app/committed.py",
        "app/staged.py",
        "app/reverted.py",
        "app/unstaged.py",
        "app/renamed.py",
        "app/plain_new.py",
        "app/deleted.py",
        "app/new file.py",
        "checks/test_just_changed.py",
        "checks/test_removed_test.py",
    }
    assert quick_check.select_tests(repo, changed) == (
        [
            "checks/inner/coverage_test.py",
            "checks/inner/test_staged_variant.py",
            "checks/inner/test_word.py",
            "checks/test_committed_variant.py",
            "checks/test_deleted_reference.py",
            "checks/test_just_changed.py",
            "checks/test_plain_new.py",
            "checks/test_renamed_behavior.py",
            "checks/test_reverted.py",
        ],
        [],
    )


def test_committed_rename_and_base_advance(repo):
    put(repo, "app/previous.py", "value = 'test data'\n")
    git(repo, "update-ref", BASE, commit(repo))
    git(repo, "branch", "future-base")
    git(repo, "mv", "app/previous.py", "app/current.py")
    commit(repo)
    git(repo, "switch", "future-base")
    put(repo, "app/base_only.py")
    git(repo, "update-ref", BASE, commit(repo))
    git(repo, "switch", "feat/quick")
    assert quick_check.changed_paths(repo) == {"app/current.py"}


def test_only_changed_tests_even_outside_checks(repo, tools_run, capsys):
    put(repo, "checks/test_unrelated.py")
    git(repo, "update-ref", BASE, commit(repo))
    put(repo, "backend/tests/thing_test.py")
    calls, _ = tools_run
    assert quick_check.main([], root=repo) == 0
    assert calls == [(repo, command) for command in check_args("backend/tests/thing_test.py")]
    assert capsys.readouterr().out.splitlines() == ["QUICK PASS", FOOTER]


def test_missing_tests_prints_each_path_and_cannot_pass(repo, tools_run, capsys):
    put(repo, "app/absent.py")
    put(repo, "app/uncovered.sh")
    put(repo, "notes.md")
    put(repo, "checks/test_extra.py", "from app.absent_suffix import thing\n")
    calls, _ = tools_run
    assert quick_check.main([], root=repo) == 1
    assert calls == [(repo, command) for command in check_args("checks/test_extra.py")]
    assert capsys.readouterr().out.splitlines() == [
        "NO TESTS FOUND: app/absent.py",
        "NO TESTS FOUND: app/uncovered.sh",
        "QUICK INCOMPLETE",
        FOOTER,
    ]


@pytest.mark.parametrize(
    ("codes", "uncovered", "exit_code", "result"),
    [
        ({}, False, 0, "QUICK PASS"),
        ({"ruff": 1}, False, 1, "QUICK FAIL"),
        ({"pytest": 2}, False, 1, "QUICK FAIL"),
        ({"ruff": 1}, True, 1, "QUICK FAIL"),
        ({}, True, 1, "QUICK INCOMPLETE"),
    ],
)
def test_result_exit_code_and_automatic_record(
    repo, session, clock, tools_run, capsys, codes, uncovered, exit_code, result
):
    put(repo, "app/example.py")
    put(repo, "backend/tests/test_example.py")
    if uncovered:
        put(repo, "app/uncovered.py")
    calls, results = tools_run
    results.update(codes)
    original_run = quick_check.run_tool

    def timed_run(root, command):
        clock(8.25)
        return original_run(root, command)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(quick_check, "run_tool", timed_run)
        assert quick_check.main([], root=repo) == exit_code
    assert calls == [(repo, command) for command in check_args("backend/tests/test_example.py")]
    expected_lines = ["NO TESTS FOUND: app/uncovered.py"] if uncovered else []
    assert capsys.readouterr().out.splitlines() == [*expected_lines, result, FOOTER]
    assert records(session / "stages.jsonl") == [
        {
            "date": "2026-12-18T22:30:08.250000+00:00",
            "branch": "feat/quick",
            "head": git(repo, "rev-parse", "HEAD"),
            "stage": "quick_check",
            "seconds": 8.25,
            "result": result,
        }
    ]


def test_previews_commands_without_running_or_logging(repo, session, tools_run, capsys):
    put(repo, "checks/test_change.py")
    calls, _ = tools_run
    assert quick_check.main(["--dry-run"], root=repo) == 0
    assert not calls
    assert not session.exists()
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].endswith(" -m ruff check")
    assert lines[1].endswith(" -m pytest -- ./checks/test_change.py")
    assert lines[2:] == [FOOTER]


def test_invalid_base_fails_with_footer(repo, capsys):
    git(repo, "update-ref", "-d", BASE)
    assert quick_check.main([], root=repo) == 1
    assert capsys.readouterr().out.splitlines() == ["Could not select changed tests.", "QUICK FAIL", FOOTER]


def test_stage_restart_records_elapsed_and_identity_at_start(repo, session, clock, capsys):
    head = git(repo, "rev-parse", "HEAD")
    assert quick_check.main(["stage", "start", "review"], root=repo) == 0
    clock(1)
    assert quick_check.main(["stage", "start", "gate"], root=repo) == 0
    clock(2.5)
    assert quick_check.main(["stage", "start", "review"], root=repo) == 0
    state = session / "stage-open.json"
    assert json.loads(state.read_bytes()) == {
        "review": {"date": "2026-12-18T22:30:02.500000+00:00", "branch": "feat/quick", "head": head},
        "gate": {"date": "2026-12-18T22:30:01+00:00", "branch": "feat/quick", "head": head},
    }

    git(repo, "switch", "-c", "feat/later")
    put(repo, "notes.md")
    assert commit(repo) != head
    clock(12.75)
    assert quick_check.main(["stage", "stop", "review"], root=repo) == 0
    assert records(session / "stages.jsonl") == [
        {
            "date": "2026-12-18T22:30:12.750000+00:00",
            "branch": "feat/quick",
            "head": head,
            "stage": "review",
            "seconds": 10.25,
            "result": "completed",
        }
    ]
    assert set(json.loads(state.read_bytes())) == {"gate"}
    assert quick_check.main(["stage", "stop", "review"], root=repo) == 1
    assert len(records(session / "stages.jsonl")) == 1
    assert capsys.readouterr().out.splitlines() == [
        "Started stage review.",
        "Started stage gate.",
        "Restarted stage review.",
        "Stopped stage review.",
        "No open stage review.",
    ]


def test_stop_with_nothing_records_nothing(repo, session, capsys):
    assert quick_check.main(["stage", "stop", "waiting_owner"], root=repo) == 1
    assert not (session / "stages.jsonl").exists()
    assert capsys.readouterr().out == "No open stage waiting_owner.\n"


@pytest.mark.parametrize(
    ("existing", "archive_count", "current_count"), [(50, 0, 51), (1999, 2000, 0), (2000, 2000, 1), (2001, 2001, 1)]
)
def test_log_rotation(repo, session, clock, existing, archive_count, current_count):
    line = json.dumps(record()) + "\n"
    active = put(repo, "runs/session/stages.jsonl", line * existing)
    assert quick_check.main(["stage", "start", "gate"], root=repo) == 0
    clock(4)
    assert quick_check.main(["stage", "stop", "gate"], root=repo) == 0
    archived = sorted(session.glob("stages-*.jsonl"))
    assert [file.name for file in archived] == (["stages-20261218T223004.000000Z.jsonl"] if archive_count else [])
    current = records(active)
    assert len(current) == current_count
    old = records(archived[0]) if archived else []
    assert len(old) == archive_count
    assert (old + current)[:-1] == [record()] * existing
    assert (old + current)[-1]["seconds"] == 4
    assert (old + current)[-1]["stage"] == "gate"
    if not current:
        clock(5)
        assert quick_check.main(["stage", "start", "gate"], root=repo) == 0
        clock(7)
        assert quick_check.main(["stage", "stop", "gate"], root=repo) == 0
        assert [row["seconds"] for row in records(active)] == [2]
        assert len(records(archived[0])) == 2000


@pytest.mark.parametrize(
    ("codes", "missing", "exit_code", "result"),
    [
        ({}, False, 0, "QUICK PASS"),
        ({"ruff": 1}, False, 1, "QUICK FAIL"),
        ({}, True, 1, "QUICK INCOMPLETE"),
    ],
)
def test_corrupt_log_does_not_change_result(repo, tools_run, capsys, codes, missing, exit_code, result):
    path = put(repo, "runs/session/stages.jsonl", "{broken\n")
    if missing:
        put(repo, "uncovered.py")
    _, results = tools_run
    results.update(codes)
    assert quick_check.main([], root=repo) == exit_code
    assert capsys.readouterr().out.splitlines()[-3:] == ["LOGGING FAILED: invalid stage JSON.", result, FOOTER]
    assert path.read_bytes() == b"{broken\n"


def test_unavailable_log_does_not_change_result(repo, tools_run, capsys):
    put(repo, "runs/session")
    calls, _ = tools_run
    assert quick_check.main([], root=repo) == 0
    assert calls == [(repo, command) for command in check_args()]
    assert capsys.readouterr().out.splitlines() == [
        "LOGGING FAILED: could not access stage files.",
        "QUICK PASS",
        FOOTER,
    ]


def test_failed_rotation_keeps_data_and_retries(repo, session, tools_run, clock, monkeypatch, capsys):
    active = put(repo, "runs/session/stages.jsonl", (json.dumps(record()) + "\n") * 1999)

    def fail_rename(path, dest):
        raise OSError("private")

    with monkeypatch.context() as patch:
        patch.setattr(type(active), "rename", fail_rename)
        assert quick_check.main([], root=repo) == 0
    assert capsys.readouterr().out.splitlines() == [
        "LOGGING FAILED: could not access stage files.",
        "QUICK PASS",
        FOOTER,
    ]
    assert len(records(active)) == 2000
    clock(1)
    assert quick_check.main([], root=repo) == 0
    archived = session / "stages-20261218T223001.000000Z.jsonl"
    assert len(records(archived)) == 2000
    assert len(records(active)) == 1


def test_report_sums_branches_and_rotated_files(repo, capsys):
    put(
        repo,
        "runs/session/stages-20261218T223000.000000Z.jsonl",
        "".join(json.dumps(row) + "\n" for row in [record("review", 15), record("waiting_owner", 5)]),
    )
    put(
        repo,
        "runs/session/stages-20261218T223001.000000Z.jsonl",
        json.dumps(record("gate", 10, "feat/another")) + "\n",
    )
    put(
        repo,
        "runs/session/stages.jsonl",
        "".join(json.dumps(row) + "\n" for row in [record("review", 5), record("waiting_owner", 5)]),
    )
    assert quick_check.main(["report"], root=repo) == 0
    assert capsys.readouterr().out.splitlines() == [
        "feat/another",
        "  gate: 10.000 s",
        "  Waiting share: 0.0%",
        "feat/quick",
        "  review: 20.000 s",
        "  waiting_owner: 10.000 s",
        "  Waiting share: 33.3%",
        "Overall waiting share: 25.0%",
    ]


def test_empty_report(repo, capsys):
    assert quick_check.main(["report"], root=repo) == 0
    assert capsys.readouterr().out == "Overall waiting share: 0.0%\n"


def test_missing_git_directory_refuses_checkout(tmp_path, capsys):
    assert quick_check.main([], root=tmp_path) == 1
    assert capsys.readouterr().out == "Run from the main checkout.\n"


def test_invalid_command_message_is_fixed(repo, capsys):
    with pytest.raises(SystemExit) as error:
        quick_check.main(["stage", "start", "private"], root=repo)
    assert error.value.code == 2
    assert capsys.readouterr().err == "Invalid command. Use --help for usage.\n"


@pytest.mark.parametrize("fail_after_append", [False, True])
def test_interrupted_manual_stop_retries_once_at_original_time(
    repo, session, clock, monkeypatch, capsys, fail_after_append
):
    assert quick_check.main(["stage", "start", "waiting_owner"], root=repo) == 0
    atomic_write = quick_check.atomic_write

    def fail_one_write(path, data):
        if (fail_after_append and data == b"{}\n") or (not fail_after_append and path.name == "stages.jsonl"):
            raise OSError("private")
        return atomic_write(path, data)

    clock(8)
    with monkeypatch.context() as patch:
        patch.setattr(quick_check, "atomic_write", fail_one_write)
        assert quick_check.main(["stage", "stop", "waiting_owner"], root=repo) == 1
    clock(20)
    assert quick_check.main(["stage", "stop", "waiting_owner"], root=repo) == 0
    assert quick_check.main(["stage", "stop", "waiting_owner"], root=repo) == 1
    assert [(row["date"], row["seconds"]) for row in records(session / "stages.jsonl")] == [
        ("2026-12-18T22:30:08+00:00", 8)
    ]
    assert capsys.readouterr().out.splitlines() == [
        "Started stage waiting_owner.",
        "LOGGING FAILED: could not access stage files.",
        "Stopped stage waiting_owner.",
        "No open stage waiting_owner.",
    ]


def test_bad_stage_open_is_reported_without_replacing_it(repo, capsys):
    state = put(repo, "runs/session/stage-open.json", '{"review": "broken"}\n')
    assert quick_check.main(["stage", "start", "gate"], root=repo) == 1
    assert state.read_bytes() == b'{"review": "broken"}\n'
    assert capsys.readouterr().out == "LOGGING FAILED: invalid stage JSON.\n"


def test_archive_collision_preserves_earlier_rotation(repo, session, clock):
    previous = put(repo, "runs/session/stages-20261218T223004.000000Z.jsonl", json.dumps(record(seconds=80)) + "\n")
    active = put(repo, "runs/session/stages.jsonl", (json.dumps(record()) + "\n") * 1999)
    assert quick_check.main(["stage", "start", "gate"], root=repo) == 0
    clock(4)
    assert quick_check.main(["stage", "stop", "gate"], root=repo) == 0
    assert records(previous) == [record(seconds=80)]
    new_archive = session / "stages-20261218T223004.000001Z.jsonl"
    assert len(records(new_archive)) == 2000
    assert active.read_bytes() == b""


def test_report_rejects_malformed_records(repo, capsys):
    put(repo, "runs/session/stages-20261218T223004.000000Z.jsonl", json.dumps(record(seconds=-3)) + "\n")
    assert quick_check.main(["report"], root=repo) == 1
    assert capsys.readouterr().out == "LOGGING FAILED: invalid stage JSON.\n"


def test_report_handles_utc_clock_moving_backwards(repo, session, clock, capsys):
    assert quick_check.main(["stage", "start", "waiting_owner"], root=repo) == 0
    clock(-1)
    assert quick_check.main(["stage", "stop", "waiting_owner"], root=repo) == 0
    assert records(session / "stages.jsonl")[0]["seconds"] == 0
    capsys.readouterr()
    assert quick_check.main(["report"], root=repo) == 0
    assert capsys.readouterr().out.splitlines() == [
        "feat/quick",
        "  waiting_owner: 0.000 s",
        "  Waiting share: 0.0%",
        "Overall waiting share: 0.0%",
    ]


def test_metadata_failure_does_not_change_check_result(repo, tools_run, monkeypatch, capsys):
    def metadata_unavailable(root):
        raise subprocess.CalledProcessError(1, ["git"])

    monkeypatch.setattr(quick_check, "stage_start", metadata_unavailable)
    assert quick_check.main([], root=repo) == 0
    assert capsys.readouterr().out.splitlines() == [
        "LOGGING FAILED: could not read Git metadata.",
        "QUICK PASS",
        FOOTER,
    ]


def test_tool_launch_failure_has_fixed_diagnostic(repo, monkeypatch, capsys):
    def unavailable(*args, **kwargs):
        raise FileNotFoundError("private")

    monkeypatch.setattr(quick_check.subprocess, "run", unavailable)
    assert quick_check.run_tool(repo, ["ruff", "check"]) == 1
    assert capsys.readouterr().out == "Could not start check tool.\n"


def test_unindexed_move_uses_staged_blob(repo):
    put(repo, "app/old.py", "original = True\n")
    git(repo, "update-ref", BASE, commit(repo))
    original = put(repo, "app/old.py", "def rewritten():\n    return 'new indexed version'\n")
    git(repo, "add", "--", "app/old.py")
    original.rename(repo / "app/new.py")
    assert quick_check.changed_paths(repo) == {"app/new.py"}


def test_uppercase_source_extension_still_needs_coverage(repo, tools_run, capsys):
    put(repo, "app/Sample.PY")
    assert quick_check.main([], root=repo) == 1
    assert capsys.readouterr().out.splitlines() == ["NO TESTS FOUND: app/Sample.PY", "QUICK INCOMPLETE", FOOTER]
