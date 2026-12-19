"""Run an approved Codex brief from the trusted main checkout."""

import hashlib
import inspect
import io
import json
import os
import re
import subprocess
import sys
import time
from contextlib import redirect_stdout
from datetime import datetime
from functools import partial
from pathlib import Path
from queue import Empty, Queue
from threading import Thread
from uuid import UUID, uuid4

if __package__:
    from . import brief_locked_table, build_prompt, github_base, session_checks, session_host, task_state, tree_run
else:
    import brief_locked_table
    import build_prompt
    import github_base
    import session_checks
    import session_host
    import task_state
    import tree_run

ROOT = session_host.ROOT
CLONE = session_host.CLONE
GATE = session_checks.GATE
BRANCH = re.compile(r"(?:feat|chore)/[a-z0-9][a-z0-9._/-]{0,119}", re.ASCII)
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", re.ASCII)
HEAD = re.compile(r"[0-9a-f]{40}", re.ASCII)
CONTAINER_ID = re.compile(r"[0-9a-f]{64}", re.ASCII)
EFFORT = ("none", "minimal", "low", "medium", "high", "xhigh")
MAX_DEADLINE = 86400
BRIEF_LIMIT = 170_000
HOST_GRACE = 15
CONTROL_TIMEOUT = 10
PROBE_LINE = 1024 * 1024
AVAILABLE = "Requested model is available for this account."
UNAVAILABLE = "Requested model is unavailable for this account."
UNVERIFIED = "Account model list could not be verified."
INVENTORY_ERROR = "Codex session refused: connector and MCP inventory must be complete and empty."
WORKDIR = "/worktrees/codex"
ISOLATION = (
    *session_host.ISOLATION_FLAGS,
    "-c",
    'sandbox_mode="workspace-write"',
    "-c",
    'approval_policy="never"',
    "-c",
    "projects={'/worktrees/codex'={trust_level='untrusted'}}",
)
SAFE_EVENT = {"session started", "turn started", "turn completed", "turn failed", "output truncated"}
TURN_FAILURES = (
    "usage limit",
    "context or token limit",
    "model or service error",
    "Codex cybersecurity policy",
    "unknown Codex turn failure",
)
PRINT = session_checks.console_print
Refused = task_state.Refused


class Parser(session_checks.ConsoleParser):
    def error(self, message):
        self.exit(2, "Invalid launcher arguments. Use --help.\n")


def arguments(argv, *, root=ROOT):
    parser = Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--task", help="task ID")
    parser.add_argument("--brief", type=Path, help="approved Markdown file in trusted main")
    parser.add_argument("--branch", help="approved feat/ or chore/ branch in the clone")
    parser.add_argument("--head", help="approved full clone commit SHA")
    parser.add_argument("--model", help="exact account model ID")
    parser.add_argument("--effort", choices=EFFORT)
    parser.add_argument("--deadline", type=int, help="active seconds, 1 through 86400")
    choices = parser.add_mutually_exclusive_group()
    choices.add_argument("--resume", action="store_true", help="resume a confirmed quota pause")
    choices.add_argument("--discard", action="store_true", help="discard the stopped attempt without launching")
    choices.add_argument(
        "--discard-and-relaunch", action="store_true", help="relaunch a stopped task at an approved head"
    )
    choices.add_argument("--leave", action="store_true", help="inspect and preserve a previous attempt")
    choices.add_argument(
        "--preview", action="store_true", help="validate arguments without checking or dispatching a task"
    )
    args = parser.parse_args(argv)
    profile = (args.task, args.brief, args.branch, args.head, args.model, args.effort, args.deadline)
    if args.discard and all(value is None for value in profile):
        return args
    if (
        None in profile
        or not task_state.TASK.fullmatch(args.task)
        or not BRANCH.fullmatch(args.branch)
        or any(part.startswith(".") or part.endswith(".lock") for part in args.branch.split("/"))
        or args.branch.endswith(".")
        or ".." in args.branch
        or "//" in args.branch
        or args.branch.endswith("/")
        or not HEAD.fullmatch(args.head)
        or not MODEL.fullmatch(args.model)
        or not 1 <= args.deadline <= MAX_DEADLINE
        or not valid_brief_path(root, args.brief)
    ):
        parser.error("")
    return args


def valid_brief_path(root, path):
    if path.anchor and not path.is_absolute():
        return False
    if os.path.normcase(path.suffix) != ".md":
        return False
    # Preview checks spelling without opening or resolving the brief.
    normalized = Path(os.path.abspath(root / path))
    if not normalized.is_relative_to(root):
        return False
    supplied = path.relative_to(root).parts if path.is_relative_to(root) else path.parts
    return all(
        part == ".."
        or (
            not part.lower().startswith(".env")
            and re.fullmatch(r"[A-Za-z0-9_ .-]+", part)
            and not part.endswith((" ", "."))
        )
        for part in (normalized.relative_to(root).parts + supplied)
        if part != path.anchor
    )


def container_env():
    env = session_host.compose_env()
    for name in tuple(env):
        if name.upper().startswith("COMPOSE_") and name.upper() != "COMPOSE_DISABLE_ENV_FILE":
            del env[name]
    env.update(UV_NO_ENV_FILE="1", MSYS_NO_PATHCONV="1", COMPOSE_PROJECT_NAME="arguswatch")
    return env


def git(root, *args):
    return tree_run.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
        cwd=root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=True,
    ).stdout.rstrip("\r\n")


def checkout(clone):
    # NUL-delimited names never reach the console. Only counts are reported.
    if Path(git(clone, "rev-parse", "--show-toplevel")).resolve() != clone.resolve():
        raise Refused("The Codex clone Git root could not be verified.")
    branch = git(clone, "branch", "--show-current")
    head = git(clone, "rev-parse", "--verify", "HEAD")
    if not HEAD.fullmatch(head):
        raise Refused("Clone head could not be verified.")
    status = git(clone, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--ignore-submodules=none")
    return branch, head, status


def approved_checkout(clone, args, current, *, clean):
    branch, head, status = current
    git(clone, "check-ref-format", "refs/heads/" + args.branch)
    if branch != args.branch or head != args.head:
        raise Refused("Clone branch or head differs from the approved checkout.")
    base = github_base.require_base(partial(git, clone))
    git(clone, "merge-base", "--is-ancestor", base, head)
    if clean and status:
        raise Refused("A clean clone checkout is required.")
    return base


def read_brief(root, relative):
    path = root / relative
    if path.resolve() != path:
        raise Refused("Approved brief path is unsafe.")
    body = task_state.read_regular(path, BRIEF_LIMIT)
    decoded = body.decode("utf-8")
    if not decoded.strip() or "\0" in decoded:
        raise Refused("Approved brief is invalid.")
    return decoded, hashlib.sha256(body).hexdigest()


def start_process(command, root, env):
    group = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
    return subprocess.Popen(
        command, cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, **group
    )


def docker_read(root, env, command):
    return (
        tree_run.run(
            ["docker", *command],
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=CONTROL_TIMEOUT,
            check=True,
        )
        .stdout.decode("ascii")
        .strip()
    )


def docker_exec(container):
    if not CONTAINER_ID.fullmatch(container):
        raise Refused("The Codex container identity could not be verified.")
    return ("docker", "exec", "-i", "--workdir", WORKDIR, container)


def service_identity(root, env):
    daemon = docker_read(root, env, ["info", "--format", "{{.ID}}"])
    container = docker_read(root, env, ["compose", "ps", "--quiet", "codex"])
    if not daemon or not CONTAINER_ID.fullmatch(container):
        raise Refused("The Codex container identity could not be verified.")
    return daemon, container


def stop_host(process):
    if process.poll() is None:
        tree_run.kill_tree(process)
    try:
        process.wait(timeout=tree_run.KILL_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        pass


def rpc(process, message):
    process.stdin.write(json.dumps(message).encode("ascii") + b"\n")
    process.stdin.flush()
    if "id" not in message:
        return None
    while line := process.stdout.readline(PROBE_LINE + 2):
        if len(line.rstrip(b"\r\n")) > PROBE_LINE or not line.endswith(b"\n"):
            raise ValueError
        value = json.loads(line)
        if not isinstance(value, dict):
            raise TypeError
        if type(value.get("id")) is int and value["id"] == message["id"]:
            if "error" in value or "result" not in value:
                raise ValueError
            return value["result"]
    raise ValueError


def model_list(process, model):
    client = {"name": "arguswatch-task-launcher", "version": "1"}
    init = rpc(process, {"id": 1, "method": "initialize", "params": {"clientInfo": client}})
    if not isinstance(init, dict):
        raise TypeError
    rpc(process, {"method": "initialized"})
    account = rpc(process, {"id": 2, "method": "account/read", "params": {"refreshToken": False}})
    if not isinstance(account, dict) or not isinstance(account.get("account"), dict):
        raise TypeError
    if account["account"].get("type") != "chatgpt":
        raise ValueError
    seen = set()
    cursor = None
    found = False
    while True:
        params = {"includeHidden": False, "cursor": cursor}
        page = rpc(process, {"id": 3 + len(seen), "method": "model/list", "params": params})
        if not isinstance(page, dict) or not isinstance(page.get("data"), list) or "nextCursor" not in page:
            raise ValueError
        for item in page["data"]:
            if not isinstance(item, dict) or not isinstance(item.get("id"), str) or not item["id"]:
                raise ValueError
            hidden = item.get("hidden")
            if type(hidden) is not bool:
                raise ValueError
            found |= not hidden and item["id"] == model
        cursor = page["nextCursor"]
        if cursor is None:
            return found
        if not isinstance(cursor, str) or not cursor or cursor in seen:
            raise ValueError
        seen.add(cursor)


def account_model(root, env, model, container, timeout=session_host.TOOL_CHECK_TIMEOUT):
    started = time.monotonic()
    process = None
    result = Queue(maxsize=1)
    try:
        command = [
            *docker_exec(container),
            "timeout",
            "--kill-after=2s",
            str(timeout),
            "codex",
            "--no-daemon",
            "app-server",
            *ISOLATION,
            "--stdio",
        ]
        process = start_process(command, root, env)

        def probe():
            with process.stdin, process.stdout:
                try:
                    result.put(model_list(process, model))
                except (OSError, TypeError, ValueError, RecursionError):
                    result.put(None)

        Thread(target=probe, daemon=True).start()
        reply = result.get(timeout=max(0, timeout - (time.monotonic() - started)))
        if reply is not None and time.monotonic() - started < timeout:
            return AVAILABLE if reply else UNAVAILABLE
    except (Empty, OSError, subprocess.SubprocessError):
        pass
    finally:
        if process is not None:
            stop_host(process)
    return UNVERIFIED


def container_worker(mode, token, *args, home="/home/agent"):
    """This source is run by the image's Python, outside the candidate checkout."""
    import ctypes
    import json
    import os
    import re
    import selectors
    import signal
    import subprocess
    import time
    from datetime import UTC, datetime
    from pathlib import Path
    from uuid import UUID

    path = Path(home) / (".arguswatch-task-" + UUID(hex=token).hex)
    receipt = path / "receipt.json"
    abort = path / "abort"

    def send(data):
        try:
            print(json.dumps(data), flush=True)
        except (BrokenPipeError, OSError):
            pass

    def finish(data):
        temp = path / "receipt.tmp"
        temp.write_bytes(json.dumps(data).encode("ascii"))
        temp.replace(receipt)

    try:
        path.mkdir(mode=0o700)
    except FileExistsError:
        claimed = False
    else:
        claimed = True
    if mode != "run":
        if claimed:
            # Atomically reserve the token even if Docker starts the old exec late.
            finish({"status": "idle"})
        elif mode == "stop" and not receipt.exists():
            abort.touch()
            end = time.monotonic() + 6
            while not receipt.exists() and time.monotonic() < end:
                time.sleep(0.05)
        send(json.loads(receipt.read_bytes()) if receipt.exists() else {"status": "active"})
        return
    if not claimed:
        return

    # Adopt escaped grandchildren as well as terminating the original group.
    if ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
        finish({"status": "idle"})
        return

    interrupted = False

    def interrupt(*_):
        nonlocal interrupted
        interrupted = True

    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, interrupt)
    deadline, *command = args
    started = time.monotonic()
    limit = started + int(deadline) / 1000
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        finish({"status": "idle"})
        return
    session = None
    quota_at = None
    pause_started_at = None
    truncation = False
    events = 0
    turn_failure = None

    def event(value):
        nonlocal events, truncation
        if events < 128 or "session" in value:
            send(value)
            events += 1
        elif not truncation:
            truncation = True
            send({"event": "output truncated"})

    def handle(line):
        nonlocal session, quota_at, pause_started_at, turn_failure
        try:
            value = json.loads(line)
            if not isinstance(value, dict):
                return
            kind = value.get("type")
            if kind == "thread.started":
                key = str(UUID(value["thread_id"]))
                if session is None:
                    session = key
                    event({"event": "session started", "session": key})
            elif kind in ("turn.started", "turn.completed", "turn.failed"):
                event({"event": kind.replace(".", " ")})
                if kind == "turn.failed":
                    turn_failure = "unknown Codex turn failure"
                    error = value.get("error")
                    if not isinstance(error, dict):
                        return
                    # Only the CLI's terminal turn error may confirm a quota stop.
                    message = error.get("message")
                    info = error.get("codexErrorInfo")
                    confirmed = info == "usageLimitExceeded" or (
                        isinstance(message, str)
                        and message.startswith(("You’ve hit your usage limit.", "You’ve hit your usage limit for "))
                    )
                    if confirmed:
                        turn_failure = "usage limit"
                        if session is not None and quota_at is None:
                            quota_at = time.monotonic()
                            pause_started_at = datetime.now(UTC).isoformat()
                    elif info in ("cyberPolicy", "cyber_policy") or (
                        isinstance(message, str)
                        and re.match(r"This [a-z]+ was flagged for possible cybersecurity risk\b", message)
                    ):
                        turn_failure = "Codex cybersecurity policy"
                    elif info == "contextWindowExceeded" or (
                        isinstance(message, str)
                        and message.startswith("Your input exceeds the context window of this model.")
                    ):
                        turn_failure = "context or token limit"
                    else:
                        # Codex serializes some variants as an object keyed by
                        # the variant name, with optional HTTP status details.
                        tag = next(iter(info)) if isinstance(info, dict) and len(info) == 1 else info
                        if tag in (
                            "serverOverloaded",
                            "internalServerError",
                            "responseStreamDisconnected",
                            "responseStreamConnectionFailed",
                            "responseTooManyFailedAttempts",
                            "httpConnectionFailed",
                        ) or (
                            isinstance(message, str)
                            and message.startswith(("stream disconnected before completion:", "unexpected status "))
                        ):
                            turn_failure = "model or service error"
        except (ValueError, KeyError, TypeError, RecursionError, AttributeError):
            return

    data = b""
    dropping = False

    def consume(chunk):
        nonlocal data, dropping, truncation
        parts = chunk.split(b"\n")
        for index, part in enumerate(parts):
            if not dropping:
                if len(data) + len(part) <= 1024 * 1024:
                    data += part
                else:
                    dropping = True
                    truncation = True
                    event({"event": "output truncated"})
            if index < len(parts) - 1:
                if not dropping:
                    handle(data)
                dropping = False
                data = b""

    fd = process.stdout.fileno()
    os.set_blocking(fd, False)
    reason = "exited"
    with selectors.DefaultSelector() as selector:
        selector.register(fd, selectors.EVENT_READ)
        while True:
            if interrupted or abort.exists():
                reason = "interrupted"
                break
            now = time.monotonic()
            if quota_at is not None and now > quota_at + 5:
                break
            if quota_at is None and now > limit:
                reason = "timed out"
                break
            if os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None:
                break
            next_check = limit if quota_at is None else quota_at + 5
            for key, _ in selector.select(min(0.05, max(0, next_check - now))):
                chunk = os.read(key.fd, 65536)
                if chunk:
                    consume(chunk)
                else:
                    selector.unregister(key.fd)

    used = int((time.monotonic() - started) * 1000)
    # The unreaped group leader pins the PGID until after the signal.
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    end = time.monotonic() + 5
    code = process.wait(timeout=max(0, end - time.monotonic()))
    while time.monotonic() < end:
        try:
            reaped, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            break
        if reaped:
            continue
        children = Path("/proc/thread-self/children").read_bytes().split()
        for child in map(int, children):
            try:
                if os.waitpid(child, os.WNOHANG) == (0, 0):
                    os.kill(child, signal.SIGKILL)
            except (ChildProcessError, ProcessLookupError):
                continue
        time.sleep(0.01)
    else:
        return  # No durable exit proof while a descendant might still be alive.
    try:
        while chunk := os.read(fd, 65536):
            consume(chunk)
    except BlockingIOError:
        return  # A writer still holds the pipe.
    process.stdout.close()
    paused = quota_at is not None and reason == "exited" and code != 0
    if paused:
        used = min(used, int((quota_at - started) * 1000))
    finish(
        {
            "status": reason,
            "exit": code,
            "session": session,
            "quota": paused,
            "paused_at": pause_started_at if paused else None,
            "elapsed_ms": used,
            "finished_at": datetime.now(UTC).isoformat(),
            "truncated": truncation,
            "turn_failure": turn_failure,
        }
    )


def control_command(container, mode, token, *args):
    if not task_state.TOKEN.fullmatch(token):
        raise Refused("Launcher process token is invalid.")
    source = inspect.getsource(container_worker) + "\nimport sys\ncontainer_worker(*sys.argv[1:])\n"
    return [*docker_exec(container), "python3", "-I", "-S", "-u", "-c", source, mode, token, *args]


def inspect_process(root, env, state, *, stop=False):
    daemon, container = state["daemon"], state["container"]
    try:
        result = tree_run.run(
            control_command(container, "stop" if stop else "inspect", state["segment"]),
            cwd=root,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=CONTROL_TIMEOUT,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        try:
            if docker_read(root, env, ["info", "--format", "{{.ID}}"]) == daemon:
                status = docker_read(
                    root, env, ["container", "ls", "--all", "--filter", f"id={container}", "--format", "{{.State}}"]
                )
                if status in ("", "exited", "dead"):
                    return {"status": "idle", "container_exited": True}
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        raise Refused("Owned container process exit could not be verified.") from None
    try:
        receipt = json.loads(result.stdout)
    except (ValueError, RecursionError):
        raise Refused("Owned container process exit could not be verified.") from None
    if not isinstance(receipt, dict) or receipt.get("status") not in (
        "active",
        "idle",
        "exited",
        "timed out",
        "interrupted",
    ):
        raise Refused("Owned container process exit could not be verified.")
    return receipt


def session_uuid(value):
    try:
        return str(UUID(value)) if isinstance(value, str) else None
    except ValueError:
        return None


def turn_command(state, remaining):
    command = [
        "codex",
        "--no-daemon",
        "exec",
        *ISOLATION,
        "--json",
        "--color",
        "never",
        "--sandbox",
        "workspace-write",
        "-C",
        WORKDIR,
        "-m",
        state["model"],
        "-c",
        f'model_reasoning_effort="{state["effort"]}"',
    ]
    if state["session"] is not None:
        session = session_uuid(state["session"])
        if session is None:
            raise Refused("Recorded session UUID is invalid.")
        command += ["resume", session]
    return control_command(state["container"], "run", state["segment"], str(remaining), *command, "-")


def stream_turn(command, root, env, prompt, timeout, on_event):
    """Feed stdin and consume the supervisor's safe events under one host deadline."""
    end = time.monotonic() + timeout
    process = start_process(command, root, env)
    events = Queue(maxsize=132)

    def send():
        with process.stdin:
            try:
                process.stdin.write(prompt)
                process.stdin.flush()
            except OSError:
                pass

    def receive():
        with process.stdout:
            try:
                while line := process.stdout.readline(4097):
                    if len(line) > 4096 or not line.endswith(b"\n"):
                        break
                    events.put(line)
            except OSError:
                pass
            finally:
                events.put(None)

    try:
        Thread(target=send, daemon=True).start()
        Thread(target=receive, daemon=True).start()
        while (line := events.get(timeout=max(0, end - time.monotonic()))) is not None:
            if time.monotonic() >= end:
                raise Empty
            value = json.loads(line)
            if not isinstance(value, dict) or value.get("event") not in SAFE_EVENT:
                raise Refused("Container progress could not be verified.")
            on_event(value)
        if process.wait(timeout=max(0, end - time.monotonic())) != 0:
            return "host transport failure"
    except (Empty, subprocess.TimeoutExpired):
        return "host timeout"
    except KeyboardInterrupt:
        return "host interruption"
    except (OSError, TypeError, ValueError, RecursionError):
        return "host transport failure"
    finally:
        stop_host(process)
    return None


def preflight(root, env, model, clone, container):
    session_host.check_clone(clone)
    try:
        session_host.verify_tool_inventory(root, env)
    except (OSError, ValueError, session_host.usage.AppServerError, subprocess.SubprocessError):
        raise Refused(INVENTORY_ERROR) from None
    result = account_model(root, env, model, container)
    if result != AVAILABLE:
        raise Refused(result)
    PRINT(AVAILABLE)


def prompt_text(brief, root, state, *, resume):
    guide_path = build_prompt.EXPERTISE["codex"]
    if guide_path.resolve() != guide_path:
        raise Refused("Codex guide path is unsafe.")
    prompt, _ = build_prompt.build("codex", brief, [], [])
    continuation = "Continue from the last completed operation in the recorded session and preserve existing work.\n"
    return (
        prompt
        + "\n"
        + session_host.facts(root, True)
        + "\n\n"
        + (continuation if resume else "")
        + f"For completion, write runs/{state['clone_run']}/summary.md. "
        + "Use Asked:, Done:, Result:, and Open items: on the first four lines, followed by ## Usage. "
        + "Under that heading write one bullet for each field using `- Label: value`. "
        + "Use these labels in the Usage block: "
        + ", ".join(task_state.USAGE_LABELS)
        + ". Write exactly normal or budget for Mode. Put notes on the Planner line or in the body. "
        + "Extra sections may follow the Usage block. Record unknown where a reading is unavailable.\n"
    ).encode("utf-8")


def progress(record, log, value):
    status = value["event"]
    if status == "session started":
        session = session_uuid(value.get("session"))
        if session is None or record.data["session"] not in (None, session):
            raise Refused("The reported session UUID could not be verified.")
        record.update(session=session, last_status=status)
    elif status != record.data["last_status"]:
        record.update(last_status=status)
    log.event(status)
    if status in ("session started", "turn started"):
        PRINT(f"Codex {status}.")


def complete(record, clone, current):
    if current[:2] != (record.data["branch"], record.data["head"]):
        raise Refused("Clone branch or head changed during the attempt.")
    try:
        body, mode = task_state.validated_summary(clone, record)
    except Refused as error:
        record.update(status="summary refused", last_status="summary refused", summary_refusal=str(error))
        raise
    task_state.atomic(record.path / "summary.md", body)
    record.update(status="completed", last_status="completed", mode=mode)
    PRINT("Task completed. The checked summary is in the host run record.")
    return 0


def failure_reason(record, log, receipt, status):
    interruption = record.data.get("interruption")
    if status == "exited":
        return None
    if status == "paused by limit":
        return "usage limit"
    if interruption == "host timeout" or receipt["status"] == "timed out":
        return "deadline"
    if interruption == "host interruption":
        return "interruption"
    if receipt.get("container_exited") is True:
        return "container exit"
    if interruption == "host transport failure":
        return "host transport failure"
    if receipt["status"] == "interrupted":
        return "interruption"
    turn_failure = receipt.get("turn_failure")
    if turn_failure in TURN_FAILURES:
        return turn_failure
    if "turn_failure" not in receipt:
        for event in reversed(log.data["events"]):
            if event["status"] == "turn failed":
                return "unknown Codex turn failure"
            if event["status"] in ("turn completed", "turn started", "resumed"):
                break
    return "Codex process exit"


def record_outcome(record, log, receipt):
    reason = receipt["status"]
    if reason == "active":
        log.finish("exit unverified", None)
        raise Refused("Owned container process exit could not be verified.")
    code = receipt.get("exit")
    elapsed = receipt.get("elapsed_ms", 0)
    if type(elapsed) is not int or elapsed < 0 or (reason != "idle" and type(code) is not int):
        raise Refused("Owned container process exit could not be verified.")
    session = session_uuid(receipt.get("session"))
    if receipt.get("session") is not None and (session is None or record.data["session"] not in (session, None)):
        raise Refused("The reported session UUID could not be verified.")

    interrupted = record.data.get("interruption")
    if reason == "exited" and code == 0 and not interrupted:
        status = "exited"
    elif reason == "exited" and receipt.get("quota") is True and session and not interrupted:
        status = "paused by limit"
    else:
        status = "interrupted"
    finished = receipt.get("finished_at") or task_state.now()
    # Persist the outcome and accounting in the same replacement for crash recovery.
    if status == "paused by limit":
        log.event(status)
    failure = failure_reason(record, log, receipt, status)
    log.finish(interrupted or status, code, truncated=receipt.get("truncated") is True, failure_reason=failure)
    record.update(
        status=status,
        last_status=interrupted or (reason if status == "interrupted" else status),
        exited_at=finished,
        exit=code,
        active_ms=record.data["active_ms"] + elapsed,
        session=session or record.data["session"],
        paused_at=(receipt.get("paused_at") or finished) if status == "paused by limit" else None,
        failure_reason=failure,
    )
    if failure:
        PRINT(f"Task outcome: {failure}. Evidence in runs/task-launcher/{record.data['run_id']}/output.json.")


def reconcile(record, root, clone, env, current, *, discard):
    state = record.data
    if state["status"] in ("running", "verifying"):
        report_recovery(state, current)
        receipt = inspect_process(root, env, state)
        if receipt["status"] == "active":
            raise Refused("The clone still has an active or unverified writer.")
        record_outcome(record, task_state.OutputLog(record), receipt)
        current = checkout(clone)
    if state["status"] == "prepared":
        record.update(status="interrupted", last_status="before spawn")
    report_recovery(state, current)
    if state["status"] == "exited" and not discard and current[:2] == (state["branch"], state["head"]):
        complete(record, clone, current)
        return True
    return False


def report_recovery(state, current):
    changed = current[2].count("\0")
    PRINT(
        f"Previous attempt started {state['started_at']}. Original head {state['head']}. "
        f"Current head {current[1]}. Git status entries {changed}. "
        f"Last status {state.get('last_status', state['status'])}."
    )


def dispatch(record, root, clone, env, prompt, remaining, identity, *, resume):
    log = task_state.OutputLog(record)
    updates = {
        "status": "running",
        "last_status": "dispatching",
        "segment": uuid4().hex,
        "interruption": None,
        "daemon": identity[0],
        "container": identity[1],
    }
    if resume:
        paused_at = record.data["paused_at"]
        resumed_at = task_state.now()
        waited = datetime.fromisoformat(resumed_at) - datetime.fromisoformat(paused_at)
        paused_ms = max(0, int(waited.total_seconds() * 1000))
        updates["paused_ms"] = record.data["paused_ms"] + paused_ms
        updates["last_pause"] = {"started_at": paused_at, "resumed_at": resumed_at, "elapsed_ms": paused_ms}
        log.event("resumed")
    else:
        fresh = time.time_ns()
        task_state.fresh_folder(clone, record.data["clone_run"])
        updates["summary_since_ns"] = fresh
        record.activate()
    record.update(**updates)
    try:
        interruption = stream_turn(
            turn_command(record.data, remaining),
            root,
            env,
            prompt,
            remaining / 1000 + HOST_GRACE,
            partial(progress, record, log),
        )
    except KeyboardInterrupt:
        interruption = "host interruption"
    except (OSError, subprocess.SubprocessError):
        interruption = "host transport failure"
    record.update(status="verifying", interruption=interruption, last_status=interruption or "verifying exit")
    if interruption:
        log.event(interruption)
    receipt = inspect_process(root, env, record.data, stop=bool(interruption))
    record_outcome(record, log, receipt)
    status = record.data["status"]
    if status == "exited":
        return complete(record, clone, checkout(clone))
    if status == "paused by limit":
        PRINT("Task paused by limit. Use --resume with the recorded task profile.")
        return 75
    if interruption == "host timeout" or receipt["status"] == "timed out":
        PRINT("Task timed out. Owned container process has exited.")
        return 124
    if interruption == "host interruption" or receipt["status"] == "interrupted":
        PRINT("Task interrupted. Owned container process has exited.")
        return 130
    raise Refused("Task did not complete. Owned container process has exited.")


def choose_previous(previous, args, base, digest):
    if previous is None or previous.data["status"] in ("completed", "abandoned"):
        if args.resume or args.discard_and_relaunch:
            raise Refused("No recoverable attempt was found.")
        return None
    state = previous.data
    if args.task != state["task"] or args.branch != state["branch"] or (args.resume and args.head != state["head"]):
        raise Refused(
            "The previous attempt belongs to a different task or approved checkout. "
            "Use --discard to clear it or --leave to inspect."
        )
    if state["status"] == "paused by limit":
        if not args.resume:
            raise Refused("Task is paused by limit. Use --resume, --discard or --leave.")
        if session_uuid(state["session"]) is None or (args.model, args.effort, args.deadline, digest, base) != (
            state["model"],
            state["effort"],
            state["deadline"],
            state["brief_digest"],
            state["base"],
        ):
            raise Refused("Resume differs from the recorded task profile. Use --discard or --leave.")
    else:
        if not args.discard_and_relaunch:
            raise Refused("Task is unfinished. Use --discard, --discard-and-relaunch or --leave.")
        if digest != state["brief_digest"]:
            raise Refused("Approved brief differs from the recorded attempt. Use --discard or --leave.")
        if (args.model, args.effort) != (state["model"], state["effort"]):
            raise Refused("Relaunch differs from the recorded model or effort. Use --discard or --leave.")
    return previous


def readable_record_tasks(path):
    """Read identity fields before the first damaged part of a state object."""
    try:
        task_state.directory(path)
        body = task_state.read_regular(path / "state.json", 65536, prefix=True)
    except (OSError, ValueError):
        return set()
    source = body.decode("utf-8", errors="replace").lstrip()
    if not source.startswith("{"):
        return set()
    decoder = json.JSONDecoder()
    tasks = set()
    rest = source[1:].lstrip()
    while rest:
        try:
            key, end = decoder.raw_decode(rest)
            rest = rest[end:].lstrip()
            if not isinstance(key, str) or not rest.startswith(":"):
                break
            rest = rest[1:].lstrip()
            value, end = decoder.raw_decode(rest)
        except (ValueError, RecursionError):
            break
        if isinstance(value, str):
            if key == "task" and task_state.TASK.fullmatch(value):
                tasks.add(value)
            elif key == "clone_run":
                match = re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{4}_([a-z0-9_-]+)-" + path.name, value)
                if match and task_state.TASK.fullmatch(match[1]):
                    tasks.add(match[1])
        rest = rest[end:].lstrip()
        if not rest.startswith(","):
            break
        rest = rest[1:].lstrip()
    return tasks


def completed_run(records, previous, task):
    if previous is not None and previous.data["status"] == "completed" and previous.data["task"] == task:
        return previous.data["run_id"]
    unreadable = False
    for path in sorted(records.iterdir()):
        if not task_state.TOKEN.fullmatch(path.name):
            continue
        try:
            record = task_state.Record.named(records, path.name)
            status = record.data["status"]
            if not isinstance(status, str) or not status:
                raise ValueError
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            tasks = readable_record_tasks(path)
            if not tasks or task in tasks:
                unreadable = True
            continue
        if status == "completed" and record.data["task"] == task:
            return path.name
    if unreadable:
        raise Refused(f"Task {task}: a run record is unreadable; cannot confirm the name is free. Use a new task name.")
    return None


def check_locked_brief(root, records, args, brief, profile):
    prose, section = brief_locked_table.brief_parts(brief)
    try:
        hits = brief_locked_table.locked_hits(root, prose)
    except (OSError, ValueError, SyntaxError):
        raise Refused("Could not read the locked tests for brief validation.") from None
    evidence = {"brief_locked_hit_count": len(hits), "brief_locked_section_present": section is not None}
    if not brief_locked_table.validate_section(section, hits):
        task_state.Record.start(records, args.task, {**profile, **evidence}, status="brief refused")
        raise Refused("Brief requires a complete 'Locked tests touching the changed files' section.")
    return evidence


def launch(args, root, clone, gate):
    session_host.check_clone(clone)
    env = container_env()
    with task_state.claim(root) as records:
        current = checkout(clone)
        previous = task_state.Record.load(records)
        if (
            previous is not None
            and previous.data["status"] not in ("completed", "abandoned")
            and reconcile(previous, root, clone, env, current, discard=args.discard)
            and (args.leave or args.task == previous.data["task"])
        ):
            return 0
        if args.discard:
            if previous is None or previous.data["status"] in ("completed", "abandoned"):
                raise Refused("No recoverable attempt was found.")
            if checkout(clone)[2]:
                raise Refused("A clean clone checkout is required.")
            previous.update(status="abandoned")
            PRINT("Previous attempt abandoned. Its evidence is preserved.")
            return 0
        if args.leave:
            PRINT("Launcher records left for inspection.")
            return 0
        run_id = completed_run(records, previous, args.task)
        if run_id is not None:
            raise Refused(f"Task {args.task} already completed (run {run_id}). Use a new task name.")
        # The interactive helper prints checkout paths. Keep this entry point's
        # report independent of those paths.
        with redirect_stdout(io.StringIO()):
            github_base.refresh(root, clone, gate)
        refresh_ok = "Main, gate and clone: local master: none, base = github/master: yes"
        try:
            brief_path = (root / args.brief).resolve()
            in_plans = brief_path.is_relative_to((root / "docs/plans").resolve())
        except RuntimeError:
            raise Refused("Approved brief path is unsafe.") from None
        check_brief = not args.resume and in_plans
        if not check_brief:
            PRINT(refresh_ok)
        current = checkout(clone)
        base = approved_checkout(clone, args, current, clean=not args.resume)
        if not valid_brief_path(root, brief_path) or (
            not in_plans and brief_path != Path(os.path.abspath(root / args.brief))
        ):
            raise Refused("Approved brief path is unsafe.")
        brief, digest = read_brief(root, brief_path)
        profile = {
            "base": base,
            "head": args.head,
            "branch": args.branch,
            "brief_digest": digest,
            "model": args.model,
            "effort": args.effort,
            "deadline": args.deadline,
        }
        brief_evidence = {}
        if check_brief:
            brief_evidence = check_locked_brief(root, records, args, brief, profile)
            PRINT(refresh_ok)
        if (
            previous is not None
            and previous.data["status"] == "summary refused"
            and not (args.resume or args.discard_and_relaunch)
            and current == (previous.data["branch"], previous.data["head"], "")
        ):
            task_state.preserve_refused_summary(clone, previous)
            if checkout(clone) != current:
                raise Refused("Clone checkout changed while preserving the refused summary.")
            previous.update(status="abandoned")
            PRINT("Previous attempt abandoned. Its evidence is preserved.")
        previous = choose_previous(previous, args, base, digest)
        saved = previous.data if args.resume else None
        model = saved["model"] if saved is not None else args.model
        remaining = args.deadline * 1000 - (saved["active_ms"] if saved is not None else 0)
        if remaining <= 0:
            raise Refused("The recorded task has exhausted its active deadline. Use --discard or --leave.")
        identity = service_identity(root, env)
        preflight(root, env, model, clone, identity[1])
        record = (
            previous
            if args.resume
            else task_state.Record.start(records, args.task, {**profile, **brief_evidence}, previous)
        )
        prompt = prompt_text(brief, root, record.data, resume=args.resume)
        session_host.check_clone(clone)
        checked = checkout(clone)
        if (
            checked != current
            or approved_checkout(clone, args, checked, clean=not args.resume) != base
            or service_identity(root, env) != identity
        ):
            raise Refused("Clone checkout changed during preflight.")
        result = dispatch(record, root, clone, env, prompt, remaining, identity, resume=args.resume)
        if result == 0 and args.discard_and_relaunch:
            previous.update(status="abandoned", replacement=record.data["run_id"])
        return result


def main(argv=None, *, root=ROOT, clone=CLONE, gate=GATE):
    root = root.resolve()
    args = arguments(argv, root=root)
    if args.preview:
        PRINT("Launcher arguments valid. Preview performs no checks or dispatch.")
        return 0
    try:
        if root == ROOT and (root != github_base.MAIN.resolve() or Path.cwd().resolve() != root):
            raise Refused("Run the launcher from the trusted main checkout.")
        return launch(args, root, clone, gate)
    except Refused as error:
        PRINT(str(error), file=sys.stderr)
    except KeyboardInterrupt:
        PRINT("Launcher interrupted. Pending records will be reconciled on the next start.", file=sys.stderr)
        return 130
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RecursionError,
        subprocess.SubprocessError,
        build_prompt.PromptError,
    ):
        PRINT("Task launcher unavailable or checkout verification failed.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
