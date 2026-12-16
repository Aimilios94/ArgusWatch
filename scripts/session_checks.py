"""Owner-run checks on a fetched commit. All commands start in the trusted main checkout."""

import argparse
import codecs
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import time
from collections import Counter
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryFile
from uuid import uuid4

if __package__:
    from . import build_prompt, core_gate, github_base, shared_core, tree_run
    from . import gate as raw_gate
else:
    import build_prompt
    import core_gate
    import gate as raw_gate
    import github_base
    import tree_run

    import shared_core

GATE = Path("C:/Worktrees/ArgusWatch-gate")
BRANCH = re.compile(r"(chore|feat)/[A-Za-z0-9][A-Za-z0-9._/-]*")
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
FINDING = re.compile(r"(?:SEVERITY: )?(high|medium|low) \| ([^|\s][^|\r\n]*:[1-9][0-9]*[^|\r\n]*) \| (\S.*)")
SEVERITIES = ("high", "medium", "low")
FINDING_LIMIT = 200
LOCATION_LIMIT = 300
PROMPT_LIMIT = 200_000
SUMMARY_LIMIT = 20_000
# The gate runs its two halves side by side, each capped at 15 minutes (scripts/gate.py); this outer
# deadline is twice that, a backstop for a hang in Git, ruff or the Docker client itself.
GATE_TIMEOUT_S = 1800
TAIL_LIMIT = 2000
VIBE_EFFORT = "medium"
VIBE_TOOLS = "read_file"
VIBE_PROBE_CAPS = ("1", "0.05", "4000", "30")
VIBE_REVIEW_CAPS = ("6", "0.5", "80000", "300")
PROBE_PROMPT = "Reply exactly NO FINDINGS. Do not use tools."
PROMPT_ROOT = Path(__file__).resolve().parents[1]
REVIEW_GUIDE, REVIEW_TASK, FORMAT_NOTE = shared_core.load_review(PROMPT_ROOT)
BRIEF = REVIEW_TASK + "\n" + FORMAT_NOTE


class Refused(ValueError):
    """Fixed diagnostic suitable for printing."""


def console_print(message, *, file=None, end="\n"):
    stream = sys.stdout if file is None else file
    encoding = getattr(stream, "encoding", None)
    if encoding:
        message = message.encode(encoding, errors="replace").decode(encoding)
    print(message, file=stream, end=end)


class ConsoleParser(argparse.ArgumentParser):
    def _print_message(self, message, file=None):
        if message:
            console_print(message, file=sys.stderr if file is None else file, end="")


def plain(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise Refused("Linked path refused.")


def write(path, value, *, temp_dir=None):
    # Replace rather than open an existing file, which could also be a hard link.
    with NamedTemporaryFile(dir=temp_dir or path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        stream.write(value.encode("utf-8") if isinstance(value, str) else value)
    try:
        plain(path)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


@contextmanager
def pin_directory(path):
    # On Windows keep the directory from being renamed or turned into a junction
    # between lstat and replacement of the summary. Open the reparse point itself.
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        api = ctypes.WinDLL("kernel32", use_last_error=True)
        create = api.CreateFileW
        create.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create.restype = wintypes.HANDLE
        handle = create(str(path), 0, 1, None, 3, 0x02200000, None)
        if handle == wintypes.HANDLE(-1).value:
            raise OSError("Cannot pin result directory.")
        try:
            plain(path)
            yield
        finally:
            api.CloseHandle(wintypes.HANDLE(handle))
    else:
        plain(path)
        yield


@contextmanager
def clone_summary(clone, commit, check_clone):
    check_clone(clone)
    with ExitStack() as stack:
        directory = clone
        stack.enter_context(pin_directory(directory))
        for name in ("runs", "host"):
            directory /= name
            plain(directory)
            directory.mkdir(exist_ok=True)
            stack.enter_context(pin_directory(directory))
        target = directory / (commit + ".txt")
        plain(target)
        yield target


def checked_base(run):
    try:
        return github_base.require_base(lambda *args: run(["git", *args]).stdout)
    except github_base.BaseError as error:
        raise Refused(str(error)) from error


def fetch(run, source, branch):
    fetched = run(
        [
            "git",
            "fetch",
            "--porcelain",
            "--no-tags",
            "--no-recurse-submodules",
            "--refmap=",
            str(source),
            "refs/heads/" + branch,
        ]
    ).stdout.split()
    if len(fetched) != 4 or fetched[3] != "FETCH_HEAD" or not OID.fullmatch(fetched[2]):
        raise Refused("Fetch result unavailable.")
    commit = run(["git", "rev-parse", "--verify", fetched[2] + "^{commit}"]).stdout.strip()
    if commit != fetched[2]:
        raise Refused("Commit unavailable.")
    return commit


def tree(commit, run):
    # Inspect names and modes before diff or checkout can materialize secret or redirected paths.
    blobs = {}
    for entry in run(["git", "ls-tree", "-rz", commit]).stdout.rstrip("\0").split("\0"):
        if not entry:
            continue
        meta, name = entry.split("\t", 1)
        parts = name.split("/")
        if (
            not name.isprintable()
            or any(part.endswith((" ", ".")) or ":" in part or "\\" in part for part in parts)
            or any(
                part.lower() == ".env" or (part.lower().startswith(".env.") and part != ".env.example")
                for part in parts
            )
            or parts[0].lower() in {".venv", ".venv-linux", "runs"}
            or not meta.startswith(("100644 ", "100755 "))
        ):
            raise Refused("Unsupported candidate tree entry.")
        blobs[name] = meta.split()[2]
    return blobs


def worktrees(run):
    records = run(["git", "worktree", "list", "--porcelain", "-z"]).stdout.split("\0\0")
    result = {}
    for record in filter(None, records):
        fields = dict(field.partition(" ")[::2] for field in record.split("\0"))
        result[Path(fields["worktree"])] = fields.get("branch")
    return result


def parse_review(output):
    counts = dict.fromkeys(SEVERITIES, 0)
    findings, cut_locations = [], []
    lines = [line for line in output.split("\n") if line.strip()]
    if lines == ["NO FINDINGS"]:
        return True, counts, findings, cut_locations
    valid = bool(lines)
    for line in lines:
        match = FINDING.fullmatch(line)
        if match and line.isprintable():
            counts[match[1]] += 1
            if len(findings) < FINDING_LIMIT:
                location = match[2].strip()
                if len(location) > LOCATION_LIMIT:
                    cut_locations.append(len(findings))
                findings.append({"severity": match[1], "location": location[:LOCATION_LIMIT]})
        else:
            valid = False
    return valid, counts, findings, cut_locations


def verdict(output):
    valid, counts, _, _ = parse_review(output)
    return valid, counts


def review_metadata(output_dir):
    model, tokens, cost = "default", None, None
    export = output_dir / "export.json"
    try:
        plain(output_dir)
        plain(export)
        data = json.loads(export.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return model, tokens, cost, None
    stop = None
    if isinstance(data, dict):
        config, usage = data.get("config"), data.get("usage")
        reason = data.get("stop_reason")
        if isinstance(reason, str):
            reason = reason.lower().replace(" ", "_").replace("-", "_")
            if reason in {
                "stop",
                "completed",
                "end_turn",
                "timeout",
                "time_limit",
                "max_time",
                "max_turns",
                "max_tokens",
                "max_price",
                "error",
                "cancelled",
                "interrupted",
                "tool_use",
            }:
                stop = reason
        if isinstance(config, dict):
            for key in ("active_model", "catalog_recommended_model"):
                name = config.get(key)
                if isinstance(name, str) and name.strip():
                    model = name
                    break
        cost = data.get("cost_usd")
        if isinstance(usage, dict):
            tokens = usage.get("total_tokens")
            cost = usage.get("cost_usd", cost)
    if type(tokens) is not int:
        tokens = None
    if type(cost) is not int and not (type(cost) is float and math.isfinite(cost)):
        cost = None
    return model, tokens, cost, stop


def run_vibe(run, command, *, timeout):
    safety = ["--approval-policy", "ask", "--enabled-tools", "read_file", "--thinking", "medium"]
    options = [
        "--prompt-file",
        "--max-turns",
        "--max-price",
        "--max-tokens",
        "--time-limit",
        "--output-dir",
    ]
    if (
        len(command) != 9 + 2 * len(options)
        or command[:2] != ["vibe", "--worktree"]
        or command[3:9] != safety
        or command[9::2] != options
        or tuple(command[12:19:2]) not in (VIBE_PROBE_CAPS, VIBE_REVIEW_CAPS)
        or timeout != int(command[18]) + 15
        or any(value.startswith("-") for value in (command[2], *command[10::2]))
    ):
        raise Refused("Unsafe Vibe review command refused.")
    try:
        result = run(["vibe", "--help"], check=False, encoding=None, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise Refused("Vibe safety options could not be verified.") from exc
    clean_help = re.sub(rb"\x1b\[[0-?]*[ -/]*[@-~]", b"", result.stdout + result.stderr)
    required = {flag.encode() for flag in (command[1], *safety[::2], *options)}
    if (
        result.returncode
        or not required.issubset(set(re.findall(rb"--[a-z][a-z-]+", clean_help)))
        or not all(re.search(rb"\b" + value + rb"\b", clean_help) for value in (b"ask", b"medium"))
    ):
        raise Refused("Vibe safety options could not be verified.")
    return run(command, check=False, encoding=None, timeout=timeout)


def vibe_failure(stderr, returncode, output, stop):
    # Report recognized errors without copying arbitrary CLI output or credentials into the clone.
    error = stderr.lower()
    if re.search(rb"\b(?:untrusted|trust this|trust the|trusted folder|not trusted)\b", error):
        return "Vibe requested folder trust. The host did not grant it."
    if re.search(rb"setup required|run .*--setup|configure .*provider", error):
        return "Vibe requested setup. Complete it on the host before retrying."
    if re.search(rb"unauthori[sz]ed|authentication failed|invalid api key|\b401\b", error):
        return "Vibe reported an authentication error."
    if re.search(rb"connection (?:error|refused|failed)|certificate verify failed|name resolution", error):
        return "Vibe reported a connection error."
    if returncode is None:
        return "Vibe exceeded the host timeout."
    if stop:
        return f"Vibe reported stop reason {stop}."
    if not output:
        return "Vibe returned no review output."
    return "Vibe returned an unsuccessful or unreadable review."


def review_prompt(run, commit):
    base = run(["git", "merge-base", github_base.BASE, commit]).stdout.strip()
    if not OID.fullmatch(base):
        raise Refused("Merge base unavailable.")
    tree(base, run)
    with TemporaryFile() as diff:
        run(["git", "diff", "--no-ext-diff", "--no-textconv", "--binary", base, commit, "--"], stdout=diff)
        diff.seek(0)
        data = diff.read(PROMPT_LIMIT * 4 + 1)
    if len(data) > PROMPT_LIMIT * 4:
        raise Refused("Diff too big for review prompt.")
    aliases = {}
    shared_core.load_roster(PROMPT_ROOT / "shared_core", redactions=aliases)
    guide = build_prompt.bounded_expertise(REVIEW_GUIDE, "embedded reviewer expertise")
    prompt, _ = build_prompt.assemble("reviewer", guide, BRIEF, [], [data.decode("utf-8")], aliases=aliases)
    if len(prompt) > PROMPT_LIMIT:
        raise Refused("Diff too big for review prompt.")
    return prompt


def review(run, commit, directory, *, probe=False):
    record = directory / "review.json"
    prompt = PROBE_PROMPT if probe else review_prompt(run, commit)
    path = directory / "prompt.txt"
    write(path, prompt)
    name = "review-" + uuid4().hex
    output_dir = directory / "vibe-export"
    plain(output_dir)
    if output_dir.exists():
        output_dir.rename(directory / name)
    turns, price, tokens_cap, seconds = VIBE_PROBE_CAPS if probe else VIBE_REVIEW_CAPS
    before = worktrees(run)
    start = time.monotonic()
    try:
        try:
            proc = run_vibe(
                run,
                [
                    "vibe",
                    "--worktree",
                    name,
                    "--approval-policy",
                    "ask",
                    "--enabled-tools",
                    VIBE_TOOLS,
                    "--thinking",
                    VIBE_EFFORT,
                    "--prompt-file",
                    str(path),
                    "--max-turns",
                    turns,
                    "--max-price",
                    price,
                    "--max-tokens",
                    tokens_cap,
                    "--time-limit",
                    seconds,
                    "--output-dir",
                    str(output_dir),
                ],
                timeout=int(seconds) + 15,
            )
            raw_output, stderr, returncode = proc.stdout, proc.stderr, proc.returncode
        except subprocess.TimeoutExpired as exc:
            raw_output, stderr, returncode = exc.stdout or b"", exc.stderr or b"", None
        try:
            output = raw_output.decode("utf-8")
        except UnicodeDecodeError:
            output = ""
            raw_output = raw_output.decode("utf-8", errors="replace").encode("utf-8")
        if len(raw_output) > 200_000:
            # A non-final decode leaves an incomplete trailing character out.
            _, boundary = codecs.utf_8_decode(raw_output[:199_994], "strict", False)
            raw_output = raw_output[:boundary] + b"\n[cut]"
        write(directory / "review_output.txt", raw_output)
    finally:
        for location, ref in worktrees(run).items():
            if location not in before and ref and ref.startswith("refs/heads/") and ref.endswith(name):
                run(["git", "worktree", "remove", str(location)])
                run(["git", "branch", "-d", ref.removeprefix("refs/heads/")])
    output = output.replace("\r\n", "\n")
    valid, counts, findings, cut_locations = parse_review(output)
    completed = valid and returncode == 0 and (not probe or output.strip() == "NO FINDINGS")
    clean = completed and not (counts["medium"] or counts["high"])
    model, tokens, cost, stop = review_metadata(output_dir)
    diagnostic = None if completed else vibe_failure(stderr + b"\n" + raw_output, returncode, output, stop)
    write(
        record,
        json.dumps(
            {
                "commit": commit,
                "clean": clean,
                "completed": completed,
                "findings": findings,
                **({"cut_locations": cut_locations} if cut_locations else {}),
                "model": model,
                "effort": VIBE_EFFORT,
                "tokens": tokens,
                "cost_usd": cost,
                "counts": counts,
                "stop_reason": stop,
                "exit_code": returncode,
                "diagnostic": diagnostic,
                "seconds": round(time.monotonic() - start, 2),
            },
            indent=2,
        ),
    )
    label = "CLEAN" if clean else "NOT CLEAN"
    action = "PROBE" if probe else "REVIEW"
    return completed, f"{action} {label} {commit}\n" + (output if completed else diagnostic)


def tail(data, limit=TAIL_LIMIT):
    """The last lines of an output as plain printable text, so a failure shows its real error."""
    if isinstance(data, bytes):
        data = data.decode("utf-8", errors="replace")
    text = (data or "").replace("\r\n", "\n")[-limit:]
    return "".join(char for char in text if char.isprintable() or char == "\n").strip()


def show_tail(directory, text):
    """Keep the real error of a failed gate: a host-only file and stderr, never the summary the clone reads."""
    if text:
        write(directory / "gate_tail.txt", text + "\n")
        console_print("Last output of the failed gate:\n" + text, file=sys.stderr)


def clear_checkout(checkout, keep):
    for item in checkout.iterdir():
        if item.name in keep:
            plain(item)
        elif item.is_symlink() or not item.is_dir():
            item.unlink()
        elif item.is_junction():
            item.rmdir()
        else:
            shutil.rmtree(item)


@contextmanager
def host_lock(root):
    # The detached checkout and per-commit results have a single writer.
    directory = root / "runs/host"
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "checks.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def review_record(directory):
    record = directory / "review.json"
    try:
        plain(record)
        return json.loads(record.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None


def review_counts(data, commit):
    if (
        isinstance(data, dict)
        and data.get("commit") == commit
        and isinstance(counts := data.get("counts"), dict)
        and all(type(counts.get(key)) is int and counts[key] >= 0 for key in SEVERITIES)
    ):
        return counts
    return None


def clean_counts(directory, commit):
    return clean_review_counts(review_record(directory), commit)


def clean_review_counts(data, commit):
    counts = review_counts(data, commit)
    if counts is not None and data.get("clean") is True and counts["high"] == counts["medium"] == 0:
        return counts
    raise Refused("Full gate requires a clean review of this commit.")


def accepted_review_counts(data, commit, accepted):
    reason = "Full gate requires a completed review with findings for this commit."
    counts = review_counts(data, commit)
    if counts is None or data.get("completed") is not True:
        raise Refused(reason)
    findings = data.get("findings")
    if not isinstance(findings, list) or len(findings) > FINDING_LIMIT:
        raise Refused(reason)
    totals = dict.fromkeys(SEVERITIES, 0)
    serious_locations = set()
    for finding in findings:
        if (
            not isinstance(finding, dict)
            or (severity := finding.get("severity")) not in SEVERITIES
            or not isinstance(location := finding.get("location"), str)
            or not location.isprintable()
            or not 0 < len(location) <= LOCATION_LIMIT
        ):
            raise Refused(reason)
        totals[severity] += 1
        if severity != "low":
            serious_locations.add(location)
    if any(totals[key] != counts[key] for key in ("high", "medium")):
        raise Refused(reason)

    # Indices distinguish shortened locations from complete locations of exactly 300 characters.
    cut_locations = data.get("cut_locations", [])
    if not isinstance(cut_locations, list) or any(
        type(index) is not int or not 0 <= index < len(findings) or len(findings[index]["location"]) != LOCATION_LIMIT
        for index in cut_locations
    ):
        raise Refused(reason)
    accepted_locations = set(accepted)
    if any(
        findings[index]["severity"] != "low" or findings[index]["location"] in accepted_locations
        for index in cut_locations
    ):
        raise Refused("Truncated finding location cannot be accepted.")
    if serious_locations - accepted_locations:
        raise Refused("Unaccepted high or medium finding.")
    if accepted_locations - serious_locations:
        raise Refused("Accepted location matches no high or medium finding.")
    return counts


def branch_changes(run, commit):
    base = run(["git", "merge-base", github_base.BASE, commit]).stdout.strip()
    if not OID.fullmatch(base):
        raise Refused("Merge base unavailable.")
    changed = run(
        [
            "git",
            "diff",
            "--name-only",
            "-z",
            "--no-renames",
            "--no-relative",
            "--ignore-submodules=none",
            base,
            commit,
            "--",
        ],
        encoding=None,
    ).stdout
    return changed.decode("utf-8").split("\0")[:-1]


def lock_commit_parent(run, commit, allowed):
    parents = run(["git", "--no-replace-objects", "rev-list", "--parents", "-n", "1", commit]).stdout.split()
    if len(parents) != 2 or parents[0] != commit or not OID.fullmatch(parents[1]):
        return None
    parent = parents[1]
    diff = run(
        [
            "git",
            "--no-replace-objects",
            "diff",
            "--raw",
            "--no-abbrev",
            "--no-renames",
            "--no-relative",
            "--ignore-submodules=none",
            "-z",
            parent,
            commit,
            "--",
        ],
        encoding=None,
    ).stdout
    entries = iter(diff.decode("utf-8", errors="surrogateescape").split("\0")[:-1])
    sources = Counter()
    targets = {}
    for metadata, path in zip(entries, entries, strict=True):
        old_mode, new_mode, old_blob, new_blob, status = metadata.removeprefix(":").split()
        if status == "D" and path.startswith("checks/proposed/") and old_mode in ("100644", "100755"):
            sources[old_mode, old_blob] += 1
        elif status in ("A", "M") and path.startswith(raw_gate.LOCKED) and new_mode in ("100644", "100755"):
            targets[path] = (new_mode, new_blob)
        else:
            return None
    if targets and targets.keys() == set(allowed) and sources == Counter(targets.values()):
        return parent
    return None


def lock_review(run, args, commit, directory):
    parent = lock_commit_parent(run, commit, args.allow_locked)
    if parent is None:
        return None
    previous = directory.parent / parent
    try:
        plain(previous)
    except Refused:
        return None
    review = review_record(previous)
    if not isinstance(review, dict) or review.get("completed") is not True:
        return None
    try:
        if args.accept_finding:
            accepted_review_counts(review, parent, args.accept_finding)
        else:
            clean_review_counts(review, parent)
    except Refused:
        return None
    return review | {"commit": commit, "reused_from": parent}


def full_gate_review(run, args, commit, directory):
    review = review_record(directory)
    # A copied review can only be used again after revalidating the move and its parent.
    direct = isinstance(review, dict) and "reused_from" not in review
    if not direct and args.allow_locked and (review_copy := lock_review(run, args, commit, directory)) is not None:
        write(directory / "review.json", json.dumps(review_copy))
        return
    if args.accept_finding:
        accepted_review_counts(review if direct else None, commit, args.accept_finding)
    else:
        clean_review_counts(review if direct else None, commit)


def gate(run, args, commit, directory, checkout, root, *, invocation=None):
    evidence_path = directory / core_gate.EVIDENCE
    if invocation is not None:
        evidence_path.unlink(missing_ok=True)
    saved = directory.parent / "gate-protected"
    if os.path.lexists(saved):
        raise Refused("Move the contents of runs/host/gate-protected back into the gate worktree before retrying.")
    if args.docs_only:
        if raw_gate.scope_violations(branch_changes(run, commit), [], docs_only=True):
            raise Refused("Docs-only gate has out-of-scope changes.")
    elif args.full:
        full_gate_review(run, args, commit, directory)
    plain(checkout)
    if checkout.resolve() != checkout.absolute():
        raise Refused("Linked gate checkout refused.")
    if checkout.exists():
        registered = worktrees(run)
        if checkout not in registered or registered[checkout] is not None:
            raise Refused("Gate checkout must be a registered detached worktree.")
        metadata = checkout / ".git"
        plain(metadata)
        pointer = metadata.read_text(encoding="utf-8").strip()
        admin = Path(pointer.removeprefix("gitdir: "))
        if (
            not pointer.startswith("gitdir: ")
            or admin.parent != root / ".git/worktrees"
            or Path((admin / "gitdir").read_text(encoding="utf-8").strip()) != metadata
        ):
            raise Refused("Unrecognized gate worktree metadata.")
        clear_checkout(checkout, {".git", ".venv", ".venv-linux"})
        run(["git", "-C", str(checkout), "checkout", "--detach", "--force", commit])
    else:
        run(["git", "worktree", "add", "--detach", str(checkout), commit])
    # Dependency installation may execute candidate code. Keep the Windows environment
    # and Git pointer outside the writable bind mount, then restore tracked files.
    saved.mkdir()  # An interrupted restoration leaves the original files here.
    try:
        for name in (".git", ".venv"):
            path = checkout / name
            if path.exists():
                path.rename(saved / name)
        try:
            sync = run(
                [
                    "docker",
                    "run",
                    "--rm",
                    "--user",
                    "1000:1000",
                    "--cap-drop",
                    "ALL",
                    "--security-opt",
                    "no-new-privileges",
                    "-e",
                    "UV_NO_ENV_FILE=1",
                    "-e",
                    "UV_PROJECT_ENVIRONMENT=.venv-linux",
                    "-v",
                    checkout.as_posix() + ":/worktrees/codex",
                    "-w",
                    "/worktrees/codex",
                    "--entrypoint",
                    "uv",
                    "arguswatch-codex:local",
                    "sync",
                    "--frozen",
                ],
                check=False,
            )
            if sync.returncode:
                write(directory / "gate.txt", sync.stdout + sync.stderr)
                raise Refused("Linux dependency sync failed. See gate.txt.")
        finally:
            clear_checkout(checkout, {".venv-linux"})
    finally:
        for path in saved.iterdir():
            path.rename(checkout / path.name)
        saved.rmdir()
    run(["git", "-C", str(checkout), "checkout", "--detach", "--force", commit])
    plain(checkout / ".venv-linux/bin")
    plain(checkout / ".venv-linux/Scripts")
    if not (checkout / ".venv-linux/bin").is_dir() or (checkout / ".venv-linux/Scripts").is_dir():
        raise Refused("Linux environment unavailable.")
    command = [
        sys.executable,
        str(root / "scripts/gate.py"),
        "--checkout",
        str(checkout),
        "--base",
        github_base.BASE,
        "--run",
        str(directory),
        *([core_gate.REQUIRE_FLAG, invocation] if invocation is not None else []),
        "--scope",
        *([] if args.docs_only else args.scope),
        "--allow-locked",
        *args.allow_locked,
    ]
    if args.docs_only:
        command.append("--docs-only")
    if not args.full:
        command.append("--linux-only")
    failures = directory / "gate_failures.md"
    failures.unlink(missing_ok=True)
    try:
        proc = run(command, check=False, timeout=GATE_TIMEOUT_S)
    except subprocess.TimeoutExpired as expired:
        partial = tail(expired.output, 4000) + "\n" + tail(expired.stderr, 4000)
        write(directory / "gate.txt", partial)
        reason = f"GATE FAIL (timed out after {GATE_TIMEOUT_S // 60} min; the process tree was killed)"
        show_tail(directory, partial)
        return False, f"{reason}\n{commit}\n", None
    write(directory / "gate.txt", proc.stdout + proc.stderr)
    line = proc.stdout.rstrip().split("\n")[-1]
    expected = "PASS" if args.full else "PARTIAL"
    ok = not proc.returncode and line.split()[:2] == ["GATE", expected]
    core = None
    status = ""
    if invocation is not None:
        refused = line.startswith(("GATE REFUSED ", "GATE FAIL this checkout has a Linux .venv;")) or any(
            re.fullmatch(r"(?:scope|locked)=[1-9][0-9]*", part) for part in line.split()
        )
        if not (refused and proc.returncode):
            try:
                plain(evidence_path)
                core = core_gate.read_evidence(evidence_path, commit, invocation)
            except Refused:
                core = None
            if core is None or (core["status"] == "FAIL" and not proc.returncode):
                status = "CORE FAIL reason=invalid-evidence\n"
                core = None
            else:
                status = core_gate.status_line(core) + "\n"
            ok = ok and core is not None and core["status"] == "PASS"
    if not ok and not line.startswith("GATE FAIL"):
        line = "GATE FAIL"
    details = ""
    if failures.exists() and not ok:
        with failures.open(encoding="utf-8") as stream:
            details = stream.read(SUMMARY_LIMIT)
    if not ok:
        show_tail(directory, tail(proc.stderr) or tail(proc.stdout))
    return ok, f"{line}\n{commit}\n{status}{details}", core


def main(argv, root, clone, check_clone, *, checkout=GATE, runner=tree_run.run, require_core=False):
    parser = ConsoleParser()
    parser.add_argument("--branch", required=True)
    if argv[0] == "gate":
        parser.add_argument("--full", action="store_true")
        parser.add_argument("--accept-finding", action="append", default=[])
        parser.add_argument("--docs-only", action="store_true")
        for flag in ("--scope", "--allow-locked"):
            parser.add_argument(flag, nargs="+", action="extend", default=[])
    else:
        parser.add_argument(
            "--probe", action="store_true", help="run a short review smoke test without the candidate diff"
        )
    args = parser.parse_args(argv[1:])
    probe = argv[0] == "review" and args.probe

    def run(command, **kwargs):
        options = {
            "cwd": root,
            "env": {**os.environ, "UV_NO_ENV_FILE": "1"},
            "stdin": subprocess.DEVNULL,
            "stdout": subprocess.PIPE,
            "stderr": subprocess.PIPE,
            "encoding": "utf-8",
            "check": True,
        }
        return runner(command, **(options | kwargs))

    try:
        if argv[0] == "gate":
            if args.accept_finding and not args.full:
                raise Refused("--accept-finding requires --full.")
            if args.docs_only and not args.full:
                raise Refused("--docs-only requires --full.")
            if args.docs_only and args.accept_finding:
                raise Refused("--docs-only and --accept-finding cannot be combined.")
        if not BRANCH.fullmatch(args.branch) or ".." in args.branch:
            raise Refused("Invalid branch.")
        with host_lock(root):
            check_clone(clone)
            commit = fetch(run, clone, args.branch)
            directory = root / "runs/host" / commit
            plain(directory)
            if probe:
                directory /= "probe"
                plain(directory)
            directory.mkdir(parents=True, exist_ok=True)
            receipt = directory / "full_gate.json"
            receipt.unlink(missing_ok=True)
            if not probe:
                with clone_summary(clone, commit, check_clone):
                    pass
            core = None
            try:
                if argv[0] == "review":
                    write(
                        directory / "review.json",
                        json.dumps(
                            {
                                "commit": commit,
                                "model": "default",
                                "effort": None,
                                "tokens": None,
                                "cost_usd": None,
                                "clean": False,
                                "completed": False,
                                "findings": [],
                                "counts": {"high": 0, "medium": 0, "low": 0},
                                "seconds": 0,
                            }
                        ),
                    )
                base = checked_base(run)
                refs = run(["git", "ls-remote", "--refs", str(clone), github_base.LOCAL, github_base.BASE]).stdout
                clone_refs = {name: oid for oid, name in (row.split() for row in refs.splitlines())}
                if github_base.LOCAL in clone_refs:
                    raise Refused("Local master exists in the Codex clone.")
                if clone_refs.get(github_base.BASE) != base:
                    raise Refused(
                        "Codex clone base must match refs/remotes/github/master in main. Run the host refresh."
                    )
                tree(commit, run)
                if argv[0] == "review":
                    ok, summary = review(run, commit, directory, probe=probe)
                else:
                    invocation = uuid4().hex if require_core else None
                    ok, summary, core = gate(run, args, commit, directory, checkout, root, invocation=invocation)
            except (ValueError, OSError, subprocess.SubprocessError, build_prompt.PromptError) as error:
                reason = str(error) if isinstance(error, Refused) else "Host check unavailable."
                action = "PROBE" if probe else argv[0].upper()
                ok, summary = False, f"{action} FAIL {commit}\n{reason}"
            summary = summary.rstrip() + "\n"
            full_receipt = None
            if ok and argv[0] == "gate" and args.full:
                full_receipt = {"commit": commit, "line": summary.split("\n", 1)[0]}
                if args.accept_finding:
                    full_receipt["accepted"] = args.accept_finding
                    lines = summary.splitlines(keepends=True)
                    lines.insert(2, "accepted: " + "; ".join(args.accept_finding) + "\n")
                    summary = "".join(lines)
                if core is not None:
                    full_receipt["core"] = core
                if args.docs_only:
                    full_receipt["docs_only"] = True
            saved_summary = summary
            if len(saved_summary) > SUMMARY_LIMIT:
                saved_summary = saved_summary[: SUMMARY_LIMIT - 7] + "\n[cut]\n"
            write(directory / "summary.txt", saved_summary)
            if not probe:
                with clone_summary(clone, commit, check_clone) as target:
                    write(target, saved_summary, temp_dir=directory)
            if full_receipt is not None:
                write(receipt, json.dumps(full_receipt))
            console_print(summary if full_receipt and "accepted" in full_receipt else saved_summary, end="")
            return int(not ok)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        console_print(str(error) if isinstance(error, Refused) else "Host check unavailable.", file=sys.stderr)
        return 1
