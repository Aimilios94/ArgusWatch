"""Portable coverage of the launcher summary handoff and bounded failure records."""

import json
import os
import subprocess
from contextlib import contextmanager
from dataclasses import dataclass

import pytest

from checks.locked.step5 import test_task_launcher as launcher_checks
from checks.locked.step5 import test_task_worker as worker_checks
from checks.locked.step5.test_task_launcher import HEAD, OTHER, SESSION, SUMMARY, make_summary, receipt
from scripts import launch_task as launcher
from scripts import task_state

rig = launcher_checks.rig
kernel = worker_checks.kernel


def details(size, heading=b"## Mutation results"):
    rows = (b"- surviving: scripts/launch_task.py branch selection\n" * 1500)[: size - len(SUMMARY) - len(heading) - 2]
    return SUMMARY + b"\n" + heading + b"\n" + rows


def noted_summary():
    summary = SUMMARY.replace(b"Mode: normal", b"Mode: normal (default assumed)")
    return summary + b"\n" + b"x" * (1140 - len(summary) - 1)


@pytest.fixture
def summary(rig, monkeypatch):
    create = launcher.inspect_process
    rig.summary = False
    fixture = {}

    def inspect(*args, **kwargs):
        result = create(*args, **kwargs)
        if "body" not in fixture:
            return result
        path = make_summary(rig.clone, rig.record().data, fixture["body"])
        action = fixture.get("action")
        if action == "stale":
            os.utime(path, (1, 1))
        elif action in ("symlink", "folder symlink"):
            original = path if action == "symlink" else path.parent
            target = rig.root / "private-target"
            original.rename(target)
            try:
                original.symlink_to(target, target_is_directory=action == "folder symlink")
            except (OSError, NotImplementedError):
                pytest.skip("symlink creation unavailable")
        return result

    monkeypatch.setattr(launcher, "inspect_process", inspect)
    return fixture


@pytest.mark.parametrize(
    ("body", "size", "mode"),
    [
        (noted_summary(), 1_140, "normal"),
        (details(19_000, b"## Findings"), 19_000, "normal"),
        (details(32_000), 32_000, "normal"),
        (details(65_536), 65_536, "normal"),
        (SUMMARY.replace(b"Mode: normal", b"Mode: budget"), len(SUMMARY), "budget"),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal - note"), len(SUMMARY) + 7, "normal"),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal -note"), len(SUMMARY) + 6, "normal"),
        (SUMMARY.replace(b"Mode: normal", "Mode: budget — note".encode()), len(SUMMARY) + 9, "budget"),
        (SUMMARY + b"\n## Details\n- Mode: fast\n", len(SUMMARY) + 25, "normal"),
        (SUMMARY.replace(b"## Usage\n\n", b"## Usage\n"), len(SUMMARY) - 1, "normal"),
    ],
    ids=(
        "1140-note",
        "19k",
        "32k-mutations",
        "64KiB",
        "budget",
        "dash",
        "dash-tight",
        "em-dash",
        "detail-bullet",
        "compact-usage",
    ),
)
def test_accepted_summary_preserves_bytes_and_records_mode(rig, summary, body, size, mode):
    assert len(body) == size
    summary["body"] = body
    assert rig.run() == 0
    record = rig.record()
    assert record.data["mode"] == mode
    assert (record.path / "summary.md").read_bytes() == body


FIRST_LINES = "Task summary has a missing or empty required label in its first four lines."
USAGE = "Task summary requires a ## Usage heading immediately after its four label lines."
ENCODING = "Task summary must be valid UTF-8 and contain no NUL bytes."
MODE = "Task summary Mode must be normal or budget, with an optional note after a space."
USAGE_FIELD = "Task summary has a missing or empty Usage label."
REDIRECTED = "Task summary is stale or redirected."


@pytest.mark.parametrize(
    ("body", "action", "message"),
    [
        (None, None, "Task summary file is missing."),
        (SUMMARY, "stale", REDIRECTED),
        (SUMMARY, "symlink", REDIRECTED),
        (SUMMARY, "folder symlink", REDIRECTED),
        (details(65_537), None, "Launcher file is unsafe, stale or oversized."),
        (SUMMARY + b"\n## Details\n## Usage\n", None, "Task summary has more than one ## Usage heading."),
        (SUMMARY.replace(b"## Usage", b"## Usage\n## Usage"), None, "Task summary has more than one ## Usage heading."),
        (SUMMARY.replace(b"Done: Implemented the task.\n", b""), None, FIRST_LINES),
        (SUMMARY.replace(b"Result: Tests passed.", b"Result:  "), None, FIRST_LINES),
        (b"\n" + SUMMARY, None, FIRST_LINES),
        (b"## Summary\n" + SUMMARY, None, FIRST_LINES),
        (b"", None, FIRST_LINES),
        (SUMMARY + b"\0", None, ENCODING),
        (SUMMARY + b"\xff", None, ENCODING),
        (SUMMARY.replace(b"## Usage", b"- Mode: normal\n## Usage"), None, USAGE),
        (SUMMARY.replace(b"## Usage", b"## Other"), None, USAGE),
        (SUMMARY.split(b"\n\n")[0], None, USAGE),
        (SUMMARY.replace(b"## Usage", b"## Usage "), None, USAGE),
        (SUMMARY.replace(b"- Planner: unknown", b"- Planner:   "), None, USAGE_FIELD),
        (SUMMARY.replace(b"- Planner: unknown", b"- Planners: unknown"), None, USAGE_FIELD),
        (SUMMARY.replace(b"- Fix rounds", b"## Details\n- Fix rounds"), None, USAGE_FIELD),
        (
            SUMMARY.replace(b"- Planner: unknown", b"- Planner: unknown\n- Planner: twice"),
            None,
            "Task summary has a duplicate Usage label.",
        ),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal(note)"), None, MODE),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal note"), None, MODE),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal -"), None, MODE),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal ()"), None, MODE),
        (SUMMARY.replace(b"Mode: normal", b"Mode: normal (note) stray"), None, MODE),
        (SUMMARY.replace(b"Mode: normal", b"Mode: fast"), None, MODE),
    ],
)
def test_summary_refusal_is_fixed_and_recorded(rig, summary, capsys, body, action, message):
    if body is not None:
        summary.update(body=body, action=action)
    assert rig.run() == 1
    assert capsys.readouterr().err == message + "\n"
    record = rig.record()
    assert record.data["status"] == record.data["last_status"] == "summary refused"
    assert record.data["summary_refusal"] == message
    assert not (record.path / "summary.md").exists()
    assert not (record.path / "summary.refused.md").exists()


@pytest.mark.parametrize("task", ["trial", "different-task"])
@pytest.mark.parametrize("refusal", ["malformed", "oversize", "stale", "missing", "symlink"])
def test_clean_unchanged_clone_auto_abandons_on_next_launch(rig, summary, capsys, task, refusal):
    body = details(65_537) if refusal == "oversize" else b"private rejected body\n"
    if refusal != "missing":
        summary.update(body=body, action=refusal)
    assert rig.run() == 1
    old = rig.record()
    assert old.data["status"] == "summary refused"
    assert rig.run("--leave") == 0
    assert rig.record().data["status"] == "summary refused"

    summary.update(body=SUMMARY, action=None)
    capsys.readouterr()
    assert rig.run(task=task) == 0
    assert "Previous attempt abandoned. Its evidence is preserved." in capsys.readouterr().out.splitlines()
    assert rig.record().data["status"] == "completed"
    assert rig.record().data["run_id"] != old.data["run_id"]
    assert json.loads((old.path / "state.json").read_bytes())["status"] == "abandoned"
    evidence = old.path / "summary.refused.md"
    if refusal in ("missing", "symlink"):
        assert not evidence.exists()
    else:
        assert evidence.read_bytes() == body[:65_536]


@pytest.mark.parametrize("problem", ["dirty", "head", "branch", "resume", "changed while copying"])
def test_auto_abandon_requires_same_clean_checkout_and_regular_launch(rig, summary, capsys, monkeypatch, problem):
    summary["body"] = b"private rejected body\n"
    assert rig.run() == 1
    old = rig.record()
    capsys.readouterr()
    args, flags = {}, ()
    if problem == "dirty":
        rig.changes = " M scripts/file.py\0"
        expected = "A clean clone checkout is required."
    elif problem == "resume":
        flags = ("--resume",)
        expected = "Task is unfinished. Use --discard, --discard-and-relaunch or --leave."
    elif problem == "changed while copying":
        real_preserve = task_state.preserve_refused_summary

        def preserve(*args):
            real_preserve(*args)
            rig.head = OTHER

        monkeypatch.setattr(task_state, "preserve_refused_summary", preserve)
        expected = "Clone checkout changed while preserving the refused summary."
    else:
        setattr(rig, problem, OTHER if problem == "head" else "feat/other")
        args[problem] = getattr(rig, problem)
        args["task"] = "different-task"
        expected = (
            "The previous attempt belongs to a different task or approved checkout. "
            "Use --discard to clear it or --leave to inspect."
        )
    assert rig.run(*flags, **args) == 1
    assert capsys.readouterr().err == expected + "\n"
    assert rig.record().data == old.data


def test_explicit_relaunch_preserves_old_attempt_until_success(rig, summary, capsys):
    summary["body"] = b"private rejected body\n"
    assert rig.run() == 1
    old = rig.record()
    summary["body"] = SUMMARY
    assert rig.run("--discard-and-relaunch") == 0
    state = task_state.Record.named(rig.records, old.data["run_id"]).data
    assert state["status"] == "abandoned"
    assert state["replacement"] == rig.record().data["run_id"]
    assert rig.record().data["previous"] == old.data["run_id"]
    assert not (old.path / "summary.refused.md").exists()
    assert "Previous attempt abandoned." not in capsys.readouterr().out


def test_explicit_discard_after_refusal(rig, summary):
    summary["body"] = b"private rejected body\n"
    assert rig.run() == 1
    old = rig.record()
    assert rig.run("--discard") == 0
    assert rig.record().data["run_id"] == old.data["run_id"]
    assert rig.record().data["status"] == "abandoned"


def test_invalid_recorded_folder_cannot_escape_summary_reader(rig, summary):
    summary["body"] = SUMMARY
    assert rig.run() == 0
    record = rig.record()
    record.data["clone_run"] = "../private"
    with pytest.raises(task_state.Refused) as refused:
        task_state.checked_summary(rig.clone, record)
    assert str(refused.value) == "Expected clone run folder is invalid."


@pytest.mark.parametrize("failure", ["open", "pin"])
def test_summary_refusal_is_fixed_on_read_or_pin_failure(rig, summary, monkeypatch, capsys, failure):
    summary["body"] = SUMMARY
    real_read = task_state.read_regular
    real_pin = task_state.session_checks.pin_directory

    def read(path, *args, **kwargs):
        if path.name == "summary.md":
            raise PermissionError("private path")
        return real_read(path, *args, **kwargs)

    @contextmanager
    def pin(path):
        if path.parent == rig.clone / "runs":
            raise task_state.session_checks.Refused("private path")
        with real_pin(path):
            yield

    if failure == "open":
        monkeypatch.setattr(task_state, "read_regular", read)
    else:
        monkeypatch.setattr(task_state.session_checks, "pin_directory", pin)
    assert rig.run() == 1
    assert capsys.readouterr().err == REDIRECTED + "\n"
    assert rig.record().data["summary_refusal"] == REDIRECTED


def test_summary_accepts_mtime_equal_to_since_ns(rig, summary):
    summary["body"] = SUMMARY
    assert rig.run() == 0
    record = rig.record()
    path = rig.clone / "runs" / record.data["clone_run"] / "summary.md"
    record.data["summary_since_ns"] = path.stat().st_mtime_ns
    assert task_state.checked_summary(rig.clone, record) == SUMMARY


def test_auto_abandon_retries_if_saving_evidence_fails(rig, summary, monkeypatch, capsys):
    summary["body"] = b"private rejected body\n"
    assert rig.run() == 1
    old = rig.record()
    original = task_state.atomic

    def fail_archive(path, body):
        if path.name == "summary.refused.md":
            raise PermissionError("private path")
        original(path, body)

    capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(task_state, "atomic", fail_archive)
        assert rig.run() == 1
        assert capsys.readouterr().err == "Task launcher unavailable or checkout verification failed.\n"
        assert rig.record().data == old.data

    summary["body"] = SUMMARY
    assert rig.run() == 0
    assert (old.path / "summary.refused.md").read_bytes() == b"private rejected body\n"


def test_prompt_states_summary_contract(rig, capsys):
    assert rig.run() == 0
    _, _, _, prompt = next(call for call in rig.calls if isinstance(call, tuple) and call[0] == "turn")
    assert b"Use Asked:, Done:, Result:, and Open items: on the first four lines, followed by ## Usage." in prompt
    assert b"write one bullet for each field using `- Label: value`" in prompt
    assert b"Mode, Planner, Claude, Codex, Elapsed, Claude usage, Codex usage, Fix rounds, Vibe reviews." in prompt
    assert b"Write exactly normal or budget for Mode." in prompt
    assert b"Put notes on the Planner line or in the body." in prompt
    assert b"Extra sections may follow the Usage block." in prompt
    assert "Task outcome:" not in capsys.readouterr().out


@dataclass
class TerminalTurn:
    event: dict
    reason: str
    paused: bool = False
    session: bool = True


FAIL = "turn.failed"
FAILED = "unknown Codex turn failure"
SERVICE = "model or service error"
CONTEXT = "context or token limit"
CYBER = "Codex cybersecurity policy"
PRIVATE = "PRIVATE TERMINAL ERROR CONTENT"


@pytest.mark.parametrize(
    "turn",
    [
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": "cyberPolicy", "message": PRIVATE}}, CYBER),
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": "cyber_policy", "message": PRIVATE}}, CYBER),
        TerminalTurn(
            {
                "type": FAIL,
                "error": {"message": "This session was flagged for possible cybersecurity risk. " + PRIVATE},
            },
            CYBER,
        ),
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": "contextWindowExceeded", "message": PRIVATE}}, CONTEXT),
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": "contextWindowExceeded"}}, CONTEXT),
        TerminalTurn(
            {"type": FAIL, "error": {"message": "Your input exceeds the context window of this model. " + PRIVATE}},
            CONTEXT,
        ),
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": "internalServerError", "message": PRIVATE}}, SERVICE),
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": "serverOverloaded", "message": PRIVATE}}, SERVICE),
        TerminalTurn(
            {"type": FAIL, "error": {"codexErrorInfo": {"httpConnectionFailed": {"httpStatusCode": 503}}}}, SERVICE
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"codexErrorInfo": {"responseStreamConnectionFailed": {"httpStatusCode": 503}}}},
            SERVICE,
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"codexErrorInfo": {"responseTooManyFailedAttempts": {"httpStatusCode": 503}}}},
            SERVICE,
        ),
        TerminalTurn(
            {
                "type": FAIL,
                "error": {
                    "codexErrorInfo": {"responseStreamDisconnected": {"httpStatusCode": 503}},
                    "message": PRIVATE,
                },
            },
            SERVICE,
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"message": "stream disconnected before completion: " + PRIVATE}}, SERVICE
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"message": "unexpected status 503 Service Unavailable: " + PRIVATE}}, SERVICE
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"codexErrorInfo": "usageLimitExceeded", "message": PRIVATE}},
            "usage limit",
            paused=True,
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"codexErrorInfo": "usageLimitExceeded", "message": PRIVATE}},
            "usage limit",
            session=False,
        ),
        TerminalTurn(
            {"type": FAIL, "error": {"message": "You’ve hit your usage limit for this model. " + PRIVATE}},
            "usage limit",
            paused=True,
        ),
        TerminalTurn({"type": FAIL, "error": {"codexErrorInfo": {"weird": 5}, "message": PRIVATE}}, FAILED),
        TerminalTurn({"type": FAIL, "error": PRIVATE}, FAILED),
        TerminalTurn(
            {"type": FAIL, "error": {"message": "This session was flagged for possible cybersecurity risked."}}, FAILED
        ),
        TerminalTurn(
            {
                "type": "item.completed",
                "item": {"text": "This session was flagged for possible cybersecurity risk. " + PRIVATE},
            },
            "Codex process exit",
        ),
    ],
)
def test_terminal_ndjson_class_survives_supervisor_and_host(kernel, rig, capsys, turn):
    kernel.code = 1
    events = [{"type": "thread.started", "thread_id": SESSION}] if turn.session else []
    events.extend([{"type": "turn.started"}, turn.event])
    kernel.reads = [b"".join(json.dumps(event).encode("ascii") + b"\n" for event in events), b""]
    kernel.run()
    supervisor = kernel.load()
    assert supervisor["turn_failure"] == (turn.reason if turn.event["type"] == FAIL else None)
    assert supervisor["quota"] is turn.paused
    assert supervisor["session"] == (SESSION if turn.session else None)
    assert supervisor["exit"] == 1
    assert PRIVATE not in json.dumps(supervisor)
    assert PRIVATE not in capsys.readouterr().out
    rig.outcome = supervisor
    rig.summary = False
    assert rig.run() == (75 if turn.paused else 1)
    assert_recorded_failure(rig, capsys, turn.reason, 1)


def assert_recorded_failure(rig, capsys, reason, exit_code):
    record = rig.record()
    captured = capsys.readouterr()
    assert (
        f"Task outcome: {reason}. Evidence in runs/task-launcher/{record.data['run_id']}/output.json."
        in captured.out.splitlines()
    )
    raw_log = (record.path / "output.json").read_bytes()
    log = json.loads(raw_log)
    assert log["failure_reason"] == record.data["failure_reason"] == reason
    assert log["exit"] == record.data["exit"] == exit_code
    assert PRIVATE not in captured.out + captured.err
    assert PRIVATE.encode() not in raw_log + (record.path / "state.json").read_bytes()


@pytest.mark.parametrize(
    ("status", "code", "interruption", "container_exited", "expected", "reason"),
    [
        ("timed out", -9, None, False, 124, "deadline"),
        ("interrupted", -9, "host timeout", False, 124, "deadline"),
        ("interrupted", -9, None, False, 130, "interruption"),
        ("exited", 1, "host interruption", False, 130, "interruption"),
        ("idle", None, "host transport failure", True, 1, "container exit"),
        ("exited", 1, "host transport failure", False, 1, "host transport failure"),
        ("exited", 17, None, False, 1, "Codex process exit"),
    ],
)
def test_host_and_container_failures_have_fixed_classes(
    rig, capsys, status, code, interruption, container_exited, expected, reason
):
    rig.outcome = receipt(status=status, code=code)
    if container_exited:
        rig.outcome["container_exited"] = True
    rig.interruption = interruption
    assert rig.run() == expected
    assert_recorded_failure(rig, capsys, reason, code)
    log = json.loads((rig.record().path / "output.json").read_bytes())
    assert log["status"] == (interruption or "interrupted")


def test_docker_can_confirm_container_exit_without_supervisor_receipt(tmp_path, monkeypatch, capsys):
    def unavailable(*args, **kwargs):
        raise subprocess.CalledProcessError(1, ["fake"])

    def docker_read(_root, _env, args):
        return "daemon" if args[0] == "info" else "exited"

    monkeypatch.setattr(launcher.tree_run, "run", unavailable)
    monkeypatch.setattr(launcher, "docker_read", docker_read)
    state = {"daemon": "daemon", "container": "c" * 64, "segment": "a" * 32}
    assert launcher.inspect_process(tmp_path, {}, state) == {"status": "idle", "container_exited": True}
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(
    ("events", "reason"),
    [
        (["turn started", "turn failed"], FAILED),
        (["turn failed", "turn completed"], "Codex process exit"),
        (["turn failed", "resumed"], "Codex process exit"),
        (["turn failed", "turn started"], "Codex process exit"),
    ],
)
def test_legacy_receipt_and_event_log_reconciliation(rig, capsys, events, reason):
    rig.outcome = {"status": "active"}
    assert rig.run() == 1
    record = rig.record()
    log = task_state.OutputLog(record)
    for event in events:
        log.event(event)
    rig.outcome = receipt(code=1)
    assert rig.run("--leave") == 0
    assert_recorded_failure(rig, capsys, reason, 1)


def test_reason_kept_when_event_log_is_full(rig, capsys):
    rig.outcome = {"status": "active"}
    assert rig.run() == 1
    record = rig.record()
    log = task_state.OutputLog(record)
    for _ in range(129):
        log.event("turn started")
    rig.outcome = receipt(code=1) | {"turn_failure": CYBER}
    assert rig.run("--leave") == 0
    assert_recorded_failure(rig, capsys, CYBER, 1)
    output = json.loads((record.path / "output.json").read_bytes())
    assert len(output["events"]) == 128
    assert output["truncated"] is True


@pytest.mark.parametrize("truncated", [True, False])
def test_supervisor_truncation_survives_without_filling_host_event_log(rig, truncated):
    rig.outcome = receipt(code=1) | {"turn_failure": CYBER, "truncated": truncated}
    assert rig.run() == 1
    output = json.loads((rig.record().path / "output.json").read_bytes())
    assert output["truncated"] is truncated


def test_new_receipt_with_no_turn_failure_cannot_reuse_old_event(rig, capsys):
    rig.outcome = {"status": "active"}
    assert rig.run() == 1
    task_state.OutputLog(rig.record()).event("turn failed")
    rig.outcome = receipt(code=1) | {"turn_failure": None}
    assert rig.run("--leave") == 0
    assert_recorded_failure(rig, capsys, "Codex process exit", 1)


def test_unrecognized_receipt_class_is_never_echoed(rig, capsys):
    rig.outcome = receipt(code=1) | {"turn_failure": PRIVATE}
    assert rig.run() == 1
    assert_recorded_failure(rig, capsys, "Codex process exit", 1)


def test_old_failure_reason_clears_after_successful_resume(rig):
    rig.outcome = receipt(code=1, quota=True)
    assert rig.run() == 75
    record = rig.record()
    assert record.data["failure_reason"] == "usage limit"
    rig.outcome = receipt()
    assert rig.run("--resume") == 0
    assert rig.record().data["failure_reason"] is None
    assert json.loads((record.path / "output.json").read_bytes())["failure_reason"] is None
    assert rig.record().data["head"] == HEAD
