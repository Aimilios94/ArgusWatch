"""Portable launcher acceptance tests with synthetic stdio and no Docker."""

import io
import json
import os
import subprocess
from itertools import pairwise
from pathlib import Path
from threading import Event
from types import SimpleNamespace

import pytest

from scripts import launch_task as launcher
from scripts import task_state

HEAD = "a" * 40
OTHER = "b" * 40
CONTAINER = "c" * 64
SESSION = "10000000-0000-4000-8000-000000000001"
MODEL = "gpt-6.2-sol"
SUMMARY = (
    b"Asked: Implement the brief.\nDone: Implemented the task.\nResult: Tests passed.\n"
    b"Open items: Review.\n\n## Usage\n\n- Mode: normal\n- Planner: unknown\n"
    b"- Claude: unknown\n- Codex: gpt-6.2-sol, medium\n- Elapsed: 1 second\n"
    b"- Claude usage: unknown\n- Codex usage: unknown\n- Fix rounds: 0\n- Vibe reviews: 0\n"
)


class Input(io.BytesIO):
    def __init__(self):
        super().__init__()
        self.closed_event = Event()

    def close(self):
        self.sent = self.getvalue()
        super().close()
        self.closed_event.set()


class ModelProcess:
    def __init__(self, *values):
        self.stdin = Input()
        self.stdout = io.BytesIO(
            b"".join(
                value if isinstance(value, bytes) else json.dumps(value).encode("ascii") + b"\n" for value in values
            )
        )
        self.killed = False

    def poll(self):
        return None

    def wait(self, *, timeout):
        return 0


def rpc_reply(index, result):
    return {"id": index, "result": result}


AUTH = rpc_reply(2, {"account": {"type": "chatgpt", "email": "private@example.test", "planType": "plus"}})
INIT = rpc_reply(1, {"userAgent": "codex/0.177.4"})


@pytest.mark.parametrize(
    ("pages", "expected"),
    [
        (
            [rpc_reply(3, {"data": [{"id": MODEL, "hidden": False}], "nextCursor": None})],
            "Requested model is available for this account.",
        ),
        (
            [rpc_reply(3, {"data": [{"id": MODEL + "-new", "hidden": False}], "nextCursor": None})],
            "Requested model is unavailable for this account.",
        ),
        (
            [rpc_reply(3, {"data": [{"id": MODEL, "hidden": True}], "nextCursor": None})],
            "Requested model is unavailable for this account.",
        ),
        (
            [
                rpc_reply(3, {"data": [], "nextCursor": "next"}),
                rpc_reply(4, {"data": [{"id": MODEL, "hidden": False}], "nextCursor": None}),
            ],
            "Requested model is available for this account.",
        ),
        ([rpc_reply(3, {"data": [{"id": MODEL, "hidden": False}]})], "Account model list could not be verified."),
        (
            [rpc_reply(3, {"data": [], "nextCursor": "x"}), rpc_reply(4, {"data": [], "nextCursor": "x"})],
            "Account model list could not be verified.",
        ),
        (
            [rpc_reply(3, {"data": [{"id": MODEL}], "nextCursor": None})],
            "Account model list could not be verified.",
        ),
        ([{"id": 3, "error": {"message": "sensitive"}}], "Account model list could not be verified."),
        ([b"private malformed reply\n"], "Account model list could not be verified."),
        ([], "Account model list could not be verified."),
    ],
)
def test_account_model_pages(monkeypatch, tmp_path, pages, expected):
    process = ModelProcess(INIT, AUTH, *pages)
    calls = []

    def start(command, root, env):
        calls.append(command)
        return process

    monkeypatch.setattr(launcher, "start_process", start)
    monkeypatch.setattr(launcher.tree_run, "kill_tree", lambda proc: setattr(proc, "killed", True))
    assert launcher.account_model(tmp_path, {}, MODEL, CONTAINER) == expected
    assert process.killed
    assert calls[0][:6] == ["docker", "exec", "-i", "--workdir", "/worktrees/codex", CONTAINER]
    assert calls[0][6:13] == ["timeout", "--kill-after=2s", "15", "codex", "--no-daemon", "app-server", "--disable"]
    assert ("-c", 'approval_policy="never"') in pairwise(calls[0])
    requests = [json.loads(line) for line in process.stdin.sent.splitlines()]
    assert [request["method"] for request in requests[:4]] == [
        "initialize",
        "initialized",
        "account/read",
        "model/list",
    ]
    assert requests[3]["params"] == {"includeHidden": False, "cursor": None}
    if len(pages) == 2:
        assert requests[4]["params"] == {"includeHidden": False, "cursor": pages[0]["result"]["nextCursor"]}


def test_model_requires_signed_in_account(monkeypatch, tmp_path):
    process = ModelProcess(INIT, rpc_reply(2, {"account": None}))
    monkeypatch.setattr(launcher, "start_process", lambda *_: process)
    monkeypatch.setattr(launcher.tree_run, "kill_tree", lambda _: None)
    assert launcher.account_model(tmp_path, {}, MODEL, CONTAINER) == "Account model list could not be verified."
    assert b"model/list" not in process.stdin.sent


@pytest.mark.parametrize("extra", [0, 1])
def test_probe_line_limit(tmp_path, monkeypatch, extra):
    notification = b'{"value":""}'
    line = notification + b" " * (1_048_576 - len(notification) + extra) + b"\n"
    process = ModelProcess(
        INIT, AUTH, line, rpc_reply(3, {"data": [{"id": MODEL, "hidden": False}], "nextCursor": None})
    )
    monkeypatch.setattr(launcher, "start_process", lambda *_: process)
    monkeypatch.setattr(launcher.tree_run, "kill_tree", lambda _: None)
    expected = ("Requested model is available for this account.", "Account model list could not be verified.")[extra]
    assert launcher.account_model(tmp_path, {}, MODEL, CONTAINER) == expected


def test_probe_unavailable_or_deadline(monkeypatch, tmp_path):
    def unavailable(*_):
        raise FileNotFoundError("sensitive path")

    monkeypatch.setattr(launcher, "start_process", unavailable)
    assert launcher.account_model(tmp_path, {}, MODEL, CONTAINER) == "Account model list could not be verified."
    process = ModelProcess(INIT, AUTH, rpc_reply(3, {"data": [{"id": MODEL, "hidden": False}], "nextCursor": None}))
    monkeypatch.setattr(launcher, "start_process", lambda *_: process)
    monkeypatch.setattr(launcher.tree_run, "kill_tree", lambda proc: setattr(proc, "killed", True))
    ticks = iter([0, 14, 15])
    monkeypatch.setattr(launcher, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    assert launcher.account_model(tmp_path, {}, MODEL, CONTAINER) == "Account model list could not be verified."
    assert process.killed


def cli(*flags, task="trial", branch="feat/trial", model=MODEL, seconds=100):
    return [
        "--task",
        task,
        "--brief",
        "approved.md",
        "--branch",
        branch,
        "--head",
        HEAD,
        "--model",
        model,
        "--effort",
        "medium",
        "--deadline",
        str(seconds),
        *flags,
    ]


@pytest.mark.parametrize(
    ("field", "edge", "over"),
    [
        ("task", "a" * 48, "a" * 49),
        ("branch", "feat/" + "a" * 120, "feat/" + "a" * 121),
        ("model", "a" * 128, "a" * 129),
        ("seconds", 86400, 86401),
        ("seconds", 1, 0),
    ],
)
def test_arg_boundaries(monkeypatch, capsys, field, edge, over):
    def forbidden(*_):
        pytest.fail("preview touched the launcher")

    monkeypatch.setattr(launcher, "launch", forbidden)
    assert launcher.main(cli("--preview", **{field: edge})) == 0
    with pytest.raises(SystemExit) as error:
        launcher.main(cli("--preview", **{field: over}))
    assert error.value.code == 2
    assert capsys.readouterr().err == "Invalid launcher arguments. Use --help.\n"


@pytest.mark.parametrize(
    "change",
    [
        ("--task", "../private"),
        ("--task", "-private"),
        ("--branch", "feat/a/../private"),
        ("--branch", "feat/x.lock/y"),
        ("--branch", "--private"),
        ("--model", "--private"),
        ("--brief", "../private.md"),
        ("--brief", "C:/private.md"),
        ("--brief", ".env/private.md"),
        ("--head", "abc"),
    ],
)
def test_unsafe_input_is_refused_without_echo(capsys, change):
    argv = cli("--preview")
    argv[argv.index(change[0]) + 1] = change[1]
    with pytest.raises(SystemExit) as error:
        launcher.main(argv)
    assert error.value.code == 2
    assert capsys.readouterr().err == "Invalid launcher arguments. Use --help.\n"


def make_summary(clone, state, body=SUMMARY):
    directory = clone / "runs" / state["clone_run"]
    directory.mkdir(parents=True, exist_ok=True)
    file = directory / "summary.md"
    file.write_bytes(body)
    stamp = max(file.stat().st_mtime_ns, state["summary_since_ns"] + 1_000_000_000)
    os.utime(file, ns=(stamp, stamp))
    return file


def receipt(*, status="exited", code=0, elapsed=1200, quota=False, session=SESSION):
    return {"status": status, "exit": code, "elapsed_ms": elapsed, "session": session, "quota": quota}


@pytest.fixture
def rig(tmp_path, monkeypatch):
    root, clone, gate = (tmp_path / name for name in ("main", "clone", "gate"))
    for path in (root, clone, gate):
        path.mkdir()
    (root / "approved.md").write_bytes(b"Implement a synthetic task.\n")
    calls = []
    rig = SimpleNamespace(
        root=root,
        clone=clone,
        calls=calls,
        branch="feat/trial",
        head=HEAD,
        changes="",
        selection=launcher.AVAILABLE,
        outcome=receipt(),
        interruption=None,
        summary=True,
    )
    rig.records = root / "runs/task-launcher"
    rig.run = lambda *flags, **kwargs: launcher.main(cli(*flags, **kwargs), root=root, clone=clone, gate=gate)
    rig.record = lambda: task_state.Record.load(rig.records)

    monkeypatch.setattr(launcher.session_host, "check_clone", lambda _: calls.append("clone"))
    monkeypatch.setattr(launcher.github_base, "refresh", lambda *args: calls.append(("refresh", args)))
    monkeypatch.setattr(launcher.github_base, "require_base", lambda _: HEAD)

    def fake_git(_, *args):
        if args[:2] == ("rev-parse", "--show-toplevel"):
            return clone.as_posix()
        if args[:2] == ("branch", "--show-current"):
            return rig.branch
        if args[:2] == ("rev-parse", "--verify"):
            return rig.head
        if args[0] == "status":
            return rig.changes
        if args[0] in ("check-ref-format", "merge-base"):
            return ""
        pytest.fail(f"unexpected Git operation {args}")

    monkeypatch.setattr(launcher, "git", fake_git)
    monkeypatch.setattr(launcher, "service_identity", lambda *_: ("daemon", CONTAINER))
    monkeypatch.setattr(launcher.session_host, "verify_tool_inventory", lambda *_: calls.append("inventory"))

    def check_model(_root, _env, model, container):
        calls.append(("model", model, container))
        return rig.selection

    monkeypatch.setattr(launcher, "account_model", check_model)
    monkeypatch.setattr(launcher.session_host, "facts", lambda *_: "&lt;outside fact&gt;")

    def stream(command, _root, _env, prompt, timeout, report):
        record = rig.record()
        calls.append(("turn", command, timeout, prompt))
        assert record.data["status"] == "running"
        assert record.data["session"] is None or "resume" in command
        report({"event": "session started", "session": SESSION, "private": "do not log"})
        assert rig.record().data["session"] == SESSION
        if rig.summary:
            make_summary(clone, record.data)
        if isinstance(rig.interruption, BaseException):
            raise rig.interruption
        return rig.interruption

    def inspect_process(_root, _env, state, *, stop=False):
        calls.append(("inspect", state["segment"], stop))
        return rig.outcome

    monkeypatch.setattr(launcher, "stream_turn", stream)
    monkeypatch.setattr(launcher, "inspect_process", inspect_process)
    return rig


def test_success_claim_prompt_and_summary(rig):
    assert rig.run() == 0
    record = rig.record()
    assert record.data["status"] == "completed"
    assert record.data["head"] == HEAD
    assert record.data["base"] == HEAD
    assert record.data["deadline"] == 100
    assert record.data["active_ms"] == 1200
    assert (record.path / "summary.md").read_bytes() == SUMMARY
    assert not (rig.clone / "runs/task-launcher").exists()
    assert rig.calls[0] == "clone"
    assert rig.calls[1][0] == "refresh"
    assert rig.calls[1][1][0] == rig.root
    before_turn = ["clone", "inventory", ("model", MODEL, CONTAINER), "clone"]
    assert rig.calls[2:6] == before_turn
    _, command, timeout, prompt = rig.calls[6]
    assert timeout == 115
    assert command[-1] == "-"
    assert command[command.index("run") + 2] == "100000"
    assert ("-c", 'approval_policy="never"') in pairwise(command)
    assert prompt.startswith(b"## Guide (read first)\n")
    assert b"Implement a synthetic task." in prompt
    assert b"&lt;outside fact&gt;" in prompt
    assert record.data["clone_run"].encode() in prompt
    log = (record.path / "output.json").read_bytes()
    assert b"do not log" not in log and b"Implement a synthetic task." not in log
    assert json.loads(log)["exit"] == 0


def test_refuses_different_branch_at_approved_head(rig, capsys):
    rig.branch = "feat/other"
    assert rig.run() == 1
    assert capsys.readouterr().err == "Clone branch or head differs from the approved checkout.\n"
    assert [call[0] if isinstance(call, tuple) else call for call in rig.calls] == ["clone", "refresh"]
    assert rig.record() is None


@pytest.mark.parametrize("unverified", [False, True])
def test_refuses_unavailable_model_before_turn(rig, capsys, unverified):
    rig.selection = (
        "Account model list could not be verified."
        if unverified
        else "Requested model is unavailable for this account."
    )
    assert rig.run() == 1
    assert capsys.readouterr().err == rig.selection + "\n"
    assert rig.calls[-2:] == ["inventory", ("model", MODEL, CONTAINER)]
    assert rig.record() is None


def test_duplicate_writer_blocks_other_task(rig, capsys):
    with task_state.claim(rig.root):
        assert rig.run(task="another") == 1
    assert capsys.readouterr().err == "A launcher already holds the clone writer claim.\n"
    assert rig.calls == ["clone"]
    assert rig.record() is None


def test_quota_pause_resumes_saved_uuid_and_remaining_deadline(rig, capsys):
    rig.summary = False
    rig.outcome = receipt(code=1, elapsed=7000, quota=True)
    assert rig.run() == 75
    paused = rig.record()
    assert paused.data["status"] == "paused by limit"
    assert paused.data["exit"] == 1
    assert paused.data["session"] == SESSION
    assert paused.data["active_ms"] == 7000
    assert paused.data["paused_at"]
    paused.update(paused_at="2000-01-01T00:00:00+00:00")
    rig.changes = " M scripts/file.py\0"
    assert rig.run("--resume", model="different") == 1
    assert capsys.readouterr().err == "Resume differs from the recorded task profile.\n"
    rig.selection = "Requested model is unavailable for this account."
    assert rig.run("--resume") == 1
    assert capsys.readouterr().err == "Requested model is unavailable for this account.\n"
    assert rig.calls[-1] == ("model", MODEL, CONTAINER)
    assert rig.record().data["status"] == "paused by limit"
    rig.selection = launcher.AVAILABLE
    rig.summary = True
    rig.outcome = receipt()
    assert rig.run("--resume") == 0
    resumed = rig.record()
    assert resumed.data["run_id"] == paused.data["run_id"]
    assert resumed.data["active_ms"] == 8200
    assert resumed.data["paused_ms"] > 800_000_000_000
    assert resumed.data["last_pause"]["started_at"] == "2000-01-01T00:00:00+00:00"
    assert resumed.data["last_pause"]["elapsed_ms"] == resumed.data["paused_ms"]
    events = json.loads((resumed.path / "output.json").read_bytes())["events"]
    assert [entry["status"] for entry in events] == ["session started", "paused by limit", "resumed", "session started"]
    _, command, timeout, _ = rig.calls[-2]
    assert command[-3:] == ["resume", SESSION, "-"]
    assert command[command.index("-m") + 1] == MODEL
    assert ("-c", 'approval_policy="never"') in pairwise(command)
    assert command[command.index("run") + 2] == "93000"
    assert timeout == 108


@pytest.mark.parametrize(
    ("interruption", "outcome_status", "expected", "stop_requested"),
    [
        (None, "timed out", 124, False),
        ("host timeout", "interrupted", 124, True),
        (KeyboardInterrupt(), "interrupted", 130, True),
    ],
)
def test_timeouts_and_interrupt_verify_container(rig, interruption, outcome_status, expected, stop_requested):
    rig.interruption = interruption
    rig.outcome = receipt(status=outcome_status, code=-9)
    assert rig.run() == expected
    record = rig.record()
    assert rig.calls[-1] == ("inspect", record.data["segment"], stop_requested)
    assert record.data["status"] == "interrupted"
    log = json.loads((record.path / "output.json").read_bytes())
    assert log["exit"] == -9
    assert log["events"][0]["status"] == "session started"
    assert not (record.path / "summary.md").exists()


def test_interrupted_writer_without_exit_refuses_all_relaunches(rig, capsys):
    rig.outcome = {"status": "active"}
    rig.interruption = "host timeout"
    assert rig.run() == 1
    assert rig.record().data["status"] == "verifying"
    assert rig.run("--discard-and-relaunch") == 1
    assert len([call for call in rig.calls if call[0] == "turn"]) == 1
    assert capsys.readouterr().err.splitlines()[-1] == "The clone still has an active or unverified writer."


def test_interrupted_task_requires_explicit_relaunch(rig, capsys):
    rig.outcome = receipt(status="interrupted", code=-9)
    assert rig.run() == 130
    interrupted = rig.record()
    capsys.readouterr()
    calls = len(rig.calls)
    rig.outcome = receipt()

    assert rig.run() == 1
    assert capsys.readouterr().err == "Task is unfinished. Use --discard-and-relaunch or --leave.\n"
    assert not any(isinstance(call, tuple) and call[0] in {"model", "turn"} for call in rig.calls[calls:])
    assert rig.record().data == interrupted.data


def test_discard_and_relaunch_keeps_evidence_and_fix_count(rig, capsys):
    rig.outcome = receipt(status="interrupted", code=-9)
    assert rig.run() == 130
    old = rig.record()
    old.update(fix_count=2)
    assert rig.run("--leave") == 0
    assert rig.record().data["run_id"] == old.data["run_id"]
    rig.changes = " M scripts/file.py\0"
    assert rig.run("--discard-and-relaunch") == 1
    assert capsys.readouterr().err == "A clean clone checkout is required.\n"
    rig.changes = ""
    rig.head = OTHER
    assert rig.run("--discard-and-relaunch") == 1
    assert capsys.readouterr().err == "Clone branch or head differs from the approved checkout.\n"
    rig.head = HEAD
    rig.outcome = receipt()
    assert rig.run("--discard-and-relaunch") == 0
    active = rig.record()
    assert active.data["previous"] == old.data["run_id"]
    assert active.data["run_id"] != old.data["run_id"]
    assert active.data["fix_count"] == 2
    assert json.loads((old.path / "state.json").read_bytes())["status"] == "abandoned"
    assert (old.path / "output.json").is_file()
    assert active.data["status"] == "completed"


def test_finished_writer_is_reconciled_without_another_turn(rig):
    rig.outcome = {"status": "active"}
    assert rig.run() == 1
    crash = rig.record()
    crash.update(status="running")
    rig.outcome = receipt()
    assert rig.run("--discard-and-relaunch") == 0
    recovered = rig.record()
    assert recovered.data["run_id"] == crash.data["run_id"]
    assert recovered.data["status"] == "completed"
    assert (recovered.path / "summary.md").read_bytes() == SUMMARY
    assert len([call for call in rig.calls if call[0] == "turn"]) == 1


@pytest.mark.parametrize(
    "kind", ["missing", "stale", "malformed", "wrong label", "missing usage field", "hard link", "other run folder"]
)
def test_summary_refused_after_clean_exit(rig, monkeypatch, capsys, kind):
    rig.summary = False
    real = launcher.inspect_process

    def inspect_process(*args, **kwargs):
        if kind != "missing":
            state = rig.record().data
            body = {
                "malformed": b"Asked: incomplete\n",
                "wrong label": SUMMARY.replace(b"Result: Tests passed.", b"Outcome: Tests passed."),
                "missing usage field": SUMMARY.replace(b"- Fix rounds: 0\n", b""),
            }.get(kind, SUMMARY)
            path = make_summary(rig.clone, state, body)
            if kind in ("stale", "other run folder"):
                os.utime(path, (1_000_000_000, 1_000_000_000))
            if kind == "other run folder":
                other = {**state, "clone_run": "2026-12-13T0000_unrelated-" + "d" * 32}
                make_summary(rig.clone, other)
            if kind == "hard link":
                os.link(path, path.with_name("duplicate.md"))
        return real(*args, **kwargs)

    monkeypatch.setattr(launcher, "inspect_process", inspect_process)
    assert rig.run() == 1
    assert capsys.readouterr().err == "Task summary is missing, stale, redirected or malformed.\n"
    record = rig.record()
    assert record.data["status"] == "summary refused"
    assert record.data["exit"] == 0
    assert not (record.path / "summary.md").exists()


def test_checkout_changed_after_input_verification_refuses_turn(rig, monkeypatch, capsys):
    def tool_change(*_):
        rig.head = OTHER

    monkeypatch.setattr(launcher.session_host, "verify_tool_inventory", tool_change)
    assert rig.run() == 1
    assert capsys.readouterr().err == "Clone checkout changed during preflight.\n"
    assert not any(isinstance(call, tuple) and call[0] == "turn" for call in rig.calls)


@pytest.mark.parametrize("extra", [0, 1])
def test_brief_and_summary_size_boundaries(tmp_path, extra):
    path = tmp_path / "approved.md"
    path.write_bytes(b"a" * (170_000 + extra))
    if extra:
        with pytest.raises(task_state.Refused, match="Launcher file is unsafe, stale or oversized."):
            launcher.read_brief(tmp_path, Path("approved.md"))
    else:
        text, digest = launcher.read_brief(tmp_path, Path("approved.md"))
        assert text == "a" * 170_000
        assert digest == "bd5e3dd0589204912125ccbe4ee9fd82af783e292f07520abb0b4ff93f51e099"
    state = {
        "run_id": "d" * 32,
        "task": "trial",
        "clone_run": "2026-12-13T0000_trial-" + "d" * 32,
        "summary_since_ns": 0,
    }
    record = task_state.Record(tmp_path, state)
    body = SUMMARY + b"o" * (65_536 + extra - len(SUMMARY))
    make_summary(tmp_path, state, body)
    if extra:
        with pytest.raises(task_state.Refused, match="Launcher file is unsafe, stale or oversized."):
            task_state.checked_summary(tmp_path, record)
    else:
        assert task_state.checked_summary(tmp_path, record) == body


@pytest.mark.parametrize("extra", [0, 1])
def test_bounded_log_keeps_terminal_exit(rig, extra):
    assert rig.run() == 0
    record = rig.record()
    log = task_state.OutputLog(record)
    for _ in range(127 + extra):
        log.event("turn started")
    log.finish("interrupted", -9)
    data = json.loads((record.path / "output.json").read_bytes())
    assert len(data["events"]) == 128
    assert data["truncated"] == bool(extra)
    assert data["exit"] == -9
    assert data["status"] == "interrupted"


@pytest.mark.parametrize("name", ["state.json", "output.json"])
def test_failed_record_write_keeps_previous_file(rig, monkeypatch, name):
    assert rig.run() == 0
    record = rig.record()
    log = task_state.OutputLog(record)
    path = record.path / name
    previous = path.read_bytes()

    def fail_sync(_fd):
        raise OSError("synthetic write failure")

    monkeypatch.setattr(task_state.os, "fsync", fail_sync)
    with pytest.raises(OSError, match="synthetic write failure"):
        if name == "state.json":
            record.update(status="interrupted")
        else:
            log.finish("interrupted", -9)
    assert path.read_bytes() == previous


def test_host_stream_wait_deadline_keeps_progress_and_kills_tree(monkeypatch, tmp_path):
    process = ModelProcess(b'{"event":"turn started"}\n')

    def wait(*, timeout):
        if not process.killed:
            assert 0 < timeout <= 3
            assert process.stdin.closed_event.wait(timeout)
            raise subprocess.TimeoutExpired("synthetic", timeout)
        assert timeout == 5
        return -9

    process.wait = wait
    monkeypatch.setattr(launcher, "start_process", lambda *_: process)
    monkeypatch.setattr(launcher.tree_run, "kill_tree", lambda proc: setattr(proc, "killed", True))
    events = []
    assert launcher.stream_turn(["fake"], tmp_path, {}, b"private prompt", 3, events.append) == "host timeout"
    assert process.killed
    assert events == [{"event": "turn started"}]
    assert process.stdin.sent == b"private prompt"
