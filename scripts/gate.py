"""The check gate: one command, one final result line.

    sh scripts/gate.sh  [options] [-- PYTEST_ARGS...]      (Git Bash)
    scripts\\gate.ps1    [options] [-- PYTEST_ARGS...]      (PowerShell)

Runs the whole suite on the Windows host and on Linux in the throwaway test container (scripts/linux_tests.sh).
Checks ruff and text-write newlines on changed Python files, scope, locked files and skip parity (a test skipped
on both systems fails the gate). Writes <run>/gate_failures.md (for Codex), <run>/gate_win.txt, <run>/gate_linux.txt and
<checkout>/runs/gate/last.json (read by the Stop hook). Newline warnings for locked files go to
<checkout>/runs/gate/warnings.txt and print before the final result:

    GATE PASS|FAIL|PARTIAL win=P/F/S linux=P/F/S ruff=ok newline=ok scope=ok locked=ok parity=ok

--linux-only skips the Windows run (always use it for Codex code before Vibe's review); the result is then PARTIAL,
never PASS.
"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path

_HERE = str(Path(__file__).resolve().parent)
if _HERE not in sys.path:  # the file is also loaded by path, not as a package
    sys.path.insert(0, _HERE)
import github_base
import tree_run

if __package__:
    from . import core_events, core_gate, generate_core, lesson_evidence
else:
    import core_events
    import core_gate
    import generate_core
    import lesson_evidence

ROOT = Path(__file__).resolve().parents[1]
# One half takes about 3 to 4 minutes when healthy; 15 minutes is about four times that,
# so a slow disk or a cold dependency install is never cut, while a hung test is.
HALF_TIMEOUT_S = 900
TIMEOUT_CODE = 124
DOCKER_CLEANUP_TIMEOUT_S = 20
GIT_BASH_SH = (
    "C:/Program Files/Git/usr/bin/sh.exe",
    "C:/Program Files/Git/bin/sh.exe",
    "C:/Program Files (x86)/Git/bin/sh.exe",
)
LOCKED = "checks/locked/"
MAX_FAILURE_LINES = 400
_EXEMPT_OPEN_RECEIVERS = {
    "tarfile",
    "zipfile",
    "gzip",
    "bz2",
    "lzma",
    "codecs",
    "os",
    "shelve",
    "dbm",
    "wave",
    "webbrowser",
    "Image",
}
# A `pytest -v` result line: "<id> STATUS[ (reason)]   [ NN%]".
_RESULT = re.compile(
    r"^(?P<id>\S.*?::.*?) (?P<status>PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)(?: \(.*\))?\s+\[\s*\d+%\]$"
)
_COLLECT_ERROR = re.compile(r"^ERROR (?P<id>\S+)(?: - .*)?$")
_SUMMARY = re.compile(r"^=+ (?P<body>.*\d+ \w+.*) in [\d.]+s(?: \([\d:]+\))? =+$")
_SUMMARY_PART = re.compile(r"(\d+) (passed|failed|skipped|errors?|xfailed|xpassed|deselected|warnings?)")
_RANK = {"PASSED": 0, "XFAIL": 0, "SKIPPED": 1, "FAILED": 2, "ERROR": 2, "XPASS": 2}


def parse_pytest(text: str) -> dict[str, str]:
    """Map test id -> worst status from `pytest -v` output (a teardown ERROR after PASSED wins); collection errors
    count as ERROR."""
    results: dict[str, str] = {}
    for line in text.splitlines():
        if match := _RESULT.match(line):
            test, status = match["id"], match["status"]
            if test not in results or _RANK[status] > _RANK[results[test]]:
                results[test] = status
        elif (match := _COLLECT_ERROR.match(line)) and "::" not in match["id"]:
            results[match["id"]] = "ERROR"
    return results


def pytest_summary(text: str) -> dict[str, int] | None:
    """Counts from pytest's final "=== N passed, ... in Xs ===" line, or None if there is none."""
    lines = [match["body"] for line in text.splitlines() if (match := _SUMMARY.match(line.strip()))]
    if not lines:
        return None
    found = {
        word.rstrip("s") if word.startswith(("error", "warning")) else word: int(number)
        for number, word in _SUMMARY_PART.findall(lines[-1])
    }
    return found


def run_problems(text: str, returncode: int | None) -> list[str]:
    """Why a pytest run can't be trusted: bad exit code, no summary line, or result lines that disagree with it."""
    problems = []
    if returncode == TIMEOUT_CODE:
        problems.append(f"timed out after {HALF_TIMEOUT_S // 60} min; the process tree was killed")
    elif returncode not in (0, 1):
        problems.append(f"pytest exit code {returncode} (interrupted, internal error or no tests)")
    summary = pytest_summary(text)
    if summary is None:
        problems.append("no pytest summary line (the run did not finish)")
        return problems
    raw = [match["status"] for line in text.splitlines() if (match := _RESULT.match(line))]
    parsed = {"passed": raw.count("PASSED"), "failed": raw.count("FAILED"), "skipped": raw.count("SKIPPED")}
    for word, number in parsed.items():
        if summary.get(word, 0) != number:
            problems.append(f"parsed {number} {word}, pytest reported {summary.get(word, 0)}")
    if returncode == 0 and (summary.get("failed") or summary.get("error")):
        problems.append("exit code 0 with failures reported")
    return problems


def counts(results: dict[str, str]) -> tuple[int, int, int]:
    passed = sum(status in ("PASSED", "XFAIL") for status in results.values())
    failed = sum(status in ("FAILED", "ERROR", "XPASS") for status in results.values())
    skipped = sum(status == "SKIPPED" for status in results.values())
    return passed, failed, skipped


def docs_path(path: str) -> bool:
    return path == "docs/roadmap.json" or (
        path.startswith("docs/")
        and path.endswith(".md")
        and path != "docs/PLAN.md"
        and not path.startswith("docs/prompts/")
    )


def scope_violations(changed: list[str], scope: list[str], *, docs_only: bool = False) -> list[str]:
    if docs_only:
        return [path for path in changed if not docs_path(path)]
    if not scope:
        return []
    return [path for path in changed if not any(fnmatch(path, pattern) for pattern in scope)]


def locked_violations(changed: list[str], allowed: list[str]) -> list[str]:
    allowed_set = {path.replace("\\", "/") for path in allowed}
    return [path for path in changed if path.startswith(LOCKED) and path not in allowed_set]


def _missing_newline(call: ast.Call) -> bool:
    if any(kw.arg == "newline" for kw in call.keywords):
        return False
    match call.func:
        case ast.Attribute(attr="write_text"):
            return len(call.args) < 4
        case ast.Attribute(attr="open") if any(kw.arg == "fileobj" for kw in call.keywords):
            return False
        case ast.Attribute(value=ast.Name(id=name), attr="open") if name in _EXEMPT_OPEN_RECEIVERS:
            return False
        case ast.Name(id="open") | ast.Attribute(value=ast.Name(id="builtins" | "io"), attr="open"):
            mode_index, newline_position = 1, 6
        case ast.Attribute(attr="open"):
            mode_index, newline_position = 0, 5
        case _:
            return False

    positional = call.args[mode_index] if len(call.args) > mode_index else None
    mode = next((kw.value for kw in call.keywords if kw.arg == "mode"), positional)
    return (
        len(call.args) < newline_position
        and isinstance(mode, ast.Constant)
        and isinstance(mode.value, str)
        and "b" not in mode.value
        and any(flag in mode.value for flag in "wax")
    )


def check_newlines(sources: dict[str, str | bytes]) -> tuple[list[str], list[str]]:
    """Return newline violations and locked-file warnings."""
    problems = []
    warnings = []
    for path, source in sources.items():
        try:
            tree = ast.parse(source, filename=path)
        except SyntaxError as exc:
            problems.append(f"{path}:{exc.lineno or 1}: cannot parse Python for newline check")
            continue
        for call in ast.walk(tree):
            if isinstance(call, ast.Call) and _missing_newline(call):
                if path.startswith(LOCKED):
                    warnings.append(f"WARN newline: {path}:{call.lineno}")
                else:
                    problems.append(f"{path}:{call.lineno}: text write requires newline=")
    return problems, warnings


def parity_violations(win: dict[str, str], linux: dict[str, str]) -> list[str]:
    """Tests that exist on both systems and are skipped on both."""
    return sorted(test for test, status in win.items() if status == "SKIPPED" and linux.get(test) == "SKIPPED")


def summary_line(result: str, parts: dict[str, str]) -> str:
    return " ".join([f"GATE {result}", *(f"{name}={value}" for name, value in parts.items())])


def failures_markdown(sections: dict[str, list[str]], outputs: dict[str, str]) -> str:
    lines = ["# Gate failures", ""]
    for name, items in sections.items():
        if items:
            lines += [f"## {name}", *(f"- {item}" for item in items), ""]
    for name, text in outputs.items():
        marker = text.find("= FAILURES =")
        if marker == -1:
            marker = text.find("= ERRORS =")
        if marker != -1:
            lines += [f"## {name} tracebacks", "```", *text[marker:].splitlines(), "```", ""]
    if len(lines) > MAX_FAILURE_LINES:
        lines = [*lines[:MAX_FAILURE_LINES], "", "(cut; full output in the run folder's gate_*.txt)"]
    return "\n".join(lines) + "\n"


def gate_result(failed: bool, linux_only: bool) -> str:
    if failed:
        return "FAIL"
    return "PARTIAL" if linux_only else "PASS"


def _git(checkout: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(checkout), *args], capture_output=True, check=True)
    return proc.stdout.decode("utf-8", errors="surrogateescape")


def changed_files(checkout: Path, base: str, docs_only: bool = False) -> tuple[list[str], bool]:
    """Files changed since the merge base with `base`, plus uncommitted ones; and whether the tree is dirty."""
    base = github_base.require_base(lambda *args: _git(checkout, *args), base)
    rename_options = ["--no-renames", "--no-relative", "--ignore-submodules=none"] if docs_only else []
    committed = _git(checkout, "diff", "--name-only", "-z", *rename_options, f"{base}...HEAD").split("\0")[:-1]
    # Environment contents are generated, including when a candidate changes .gitignore.
    status = _git(
        checkout,
        "status",
        "--porcelain",
        "-z",
        "--untracked-files=all",
        *(["--no-renames", "--ignore-submodules=none"] if docs_only else []),
        "--",
        *([] if docs_only else [":(top,exclude).venv", ":(top,exclude).venv-linux"]),
    )
    entries = iter(status.split("\0")[:-1])
    dirty = []
    for entry in entries:
        if docs_only or not entry[3:].startswith("runs/"):
            dirty.append(entry[3:])
        if "R" in entry[:2] or "C" in entry[:2]:
            next(entries)  # With -z the destination comes first, then the original path.
    return sorted(set(committed) | set(dirty)), bool(dirty)


def _is_linux_venv(venv: Path) -> bool:
    # bin/python is a Linux symlink that Windows can't stat; the folders are enough.
    return (venv / "bin").is_dir() and not (venv / "Scripts").is_dir()


def _venv_is_linux(checkout: Path) -> bool:
    return _is_linux_venv(checkout / ".venv")


def _linux_venv(checkout: Path) -> str:
    return ".venv-linux" if _is_linux_venv(checkout / ".venv-linux") else ".venv"


def find_sh() -> str:
    """The Git Bash `sh`, found on PATH or in the usual Git for Windows folders, so the gate also runs from PowerShell."""
    found = shutil.which("sh")
    if found:
        return found
    for candidate in GIT_BASH_SH:
        if Path(candidate).is_file():
            return candidate
    raise FileNotFoundError("sh not found: run the gate from Git Bash or install Git for Windows")


def _decode(data: bytes | str | None) -> str:
    if isinstance(data, bytes):
        return data.decode("utf-8", errors="replace")
    return data or ""


def run_windows(checkout: Path, out: Path, pytest_args: list[str]) -> tuple[str, int]:
    command = ["uv", "run", "--frozen", "pytest", "-v", "-rfE", "--tb=short", "-p", "no:cacheprovider"]
    try:
        proc = tree_run.run(
            [*command, "--continue-on-collection-errors", *pytest_args],
            cwd=checkout,
            capture_output=True,
            text=True,
            check=False,
            timeout=HALF_TIMEOUT_S,
        )
        text, code = proc.stdout + proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as expired:
        text, code = _decode(expired.output) + _decode(expired.stderr), TIMEOUT_CODE
    out.write_text(text, encoding="utf-8", newline="\n")
    return out.read_text(encoding="utf-8"), code


def run_linux(checkout: Path, out: Path, pytest_args: list[str]) -> tuple[str, int]:
    out.unlink(missing_ok=True)
    gate_id = uuid.uuid4().hex
    env = {
        **os.environ,
        "ARGUS_CHECKOUT": checkout.as_posix(),
        "ARGUS_VENV": _linux_venv(checkout),
        "ARGUS_GATE_ID": gate_id,
    }
    args = ["-v", "-rfE", "--tb=short", "--continue-on-collection-errors", *pytest_args]
    code = TIMEOUT_CODE
    try:
        proc = tree_run.run(
            [find_sh(), str(ROOT / "scripts" / "linux_tests.sh"), out.as_posix(), *args],
            env=env,
            check=False,
            timeout=HALF_TIMEOUT_S,
        )
        code = proc.returncode
    except subprocess.TimeoutExpired:
        # Killing the client leaves the throwaway container running; remove it by its gate label.
        # A hung Docker daemon or a missing binary must not crash the deadline path.
        try:
            stale = subprocess.run(
                ["docker", "ps", "-q", "--filter", f"label=arguswatch.gate={gate_id}"],
                capture_output=True,
                text=True,
                check=False,
                timeout=DOCKER_CLEANUP_TIMEOUT_S,
            ).stdout.split()
            if stale:
                subprocess.run(
                    ["docker", "rm", "-f", *stale],
                    capture_output=True,
                    check=False,
                    timeout=DOCKER_CLEANUP_TIMEOUT_S,
                )
        except (OSError, subprocess.SubprocessError):
            pass
    return (out.read_text(encoding="utf-8") if out.exists() else ""), code


def ruff(checkout: Path, files: list[str]) -> list[str]:
    python = [path for path in files if path.endswith(".py") and (checkout / path).exists()]
    if not python:
        return []
    problems = []
    for command in (["check", "--output-format", "concise"], ["format", "--check"]):
        proc = subprocess.run(
            [
                sys.executable,
                "-I",
                "-m",
                "ruff",
                *command,
                "--config",
                str(ROOT / "pyproject.toml"),
                "--",
                *(str(checkout / path) for path in python),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        found = [line for line in proc.stdout.splitlines() if line.strip()]
        if proc.returncode not in (0, 1) or (proc.returncode and not found):
            # ruff missing or crashed: never read that as "ok".
            problems.append(f"ruff {command[0]} did not run (exit {proc.returncode}): {proc.stderr.strip()[:200]}")
        elif proc.returncode:
            problems += found[:50]
    return problems


def main(argv: list[str] | None = None, *, installed: bool = False) -> int:
    argv = sys.argv[1:] if argv is None else argv
    pytest_args: list[str] = []
    if "--" in argv:
        cut = argv.index("--")
        argv, pytest_args = argv[:cut], argv[cut + 1 :]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--checkout", type=Path, default=ROOT)
    parser.add_argument("--base", choices=[github_base.BASE], default=github_base.BASE)
    parser.add_argument(core_gate.REQUIRE_FLAG, help=argparse.SUPPRESS)
    parser.add_argument("--scope", nargs="*", default=[], help="globs every changed file must match")
    parser.add_argument("--docs-only", action="store_true", help="require the PLAN 52 documentation scope")
    parser.add_argument("--allow-locked", nargs="*", default=[], help="locked files approved to change")
    parser.add_argument("--linux-only", action="store_true", help="no Windows run (Codex code before Vibe)")
    parser.add_argument("--run", type=Path, help="folder for the outputs (default <checkout>/runs/gate)")
    args = parser.parse_args(argv)

    invocation = args.internal_core_run or (uuid.uuid4().hex if installed else None)
    checkout = args.checkout.resolve()
    if (checkout / ".env").exists() and not (_is_linux_venv(checkout / ".venv-linux") or _venv_is_linux(checkout)):
        print(
            "GATE REFUSED no Linux venv in this checkout; use: "
            "uv run --no-env-file python scripts/session_host.py gate --branch <branch> --full"
        )
        return 2
    state_dir = checkout / "runs" / "gate"
    warnings_file = state_dir / "warnings.txt"
    run = (args.run or state_dir).resolve()
    run.mkdir(parents=True, exist_ok=True)
    evidence_path = run / core_gate.EVIDENCE
    if invocation is not None:
        evidence_path.unlink(missing_ok=True)
        (state_dir / "last.json").unlink(missing_ok=True)
    if not args.linux_only and _venv_is_linux(checkout):
        warnings_file.unlink(missing_ok=True)
        print("GATE FAIL this checkout has a Linux .venv; use --linux-only here (Windows runs happen after Vibe)")
        return 2

    try:
        changed, dirty = changed_files(checkout, args.base, args.docs_only)
    except github_base.BaseError as error:
        print(f"GATE REFUSED {error}")
        return 2
    scope = scope_violations(changed, args.scope, docs_only=args.docs_only)
    locked = locked_violations(changed, args.allow_locked)
    core = core_gate.compare(checkout) if invocation is not None and not (scope or locked) else None
    lesson_failures = lesson_evidence.gate_lines(checkout, args.base) if core is not None and changed else []
    lint = ruff(checkout, changed)
    newlines, warnings = check_newlines(
        {
            path: (checkout / path).read_bytes()
            for path in changed
            if path.endswith(".py") and (checkout / path).is_file()
        }
    )
    state_dir.mkdir(parents=True, exist_ok=True)
    warnings_file.write_text("".join(f"{warning}\n" for warning in warnings), encoding="utf-8", newline="\n")

    with ThreadPoolExecutor(max_workers=2) as pool:
        linux_job = pool.submit(run_linux, checkout, run / "gate_linux.txt", pytest_args)
        win_job = None if args.linux_only else pool.submit(run_windows, checkout, run / "gate_win.txt", pytest_args)
        linux_text, linux_code = linux_job.result()
        win_text, win_code = win_job.result() if win_job else ("", 0)
    linux = parse_pytest(linux_text)
    win = parse_pytest(win_text) if win_job else {}
    parity = [] if args.linux_only else parity_violations(win, linux)
    linux_run = run_problems(linux_text, linux_code)
    win_run = run_problems(win_text, win_code) if win_job else []

    def failing(results: dict[str, str]) -> list[str]:
        return sorted(test for test, status in results.items() if status in ("FAILED", "ERROR", "XPASS"))

    no_linux = not linux
    no_win = bool(win_job) and not win
    failed = bool(
        scope
        or locked
        or lint
        or newlines
        or parity
        or failing(linux)
        or failing(win)
        or no_linux
        or no_win
        or linux_run
        or win_run
        or lesson_failures
    )
    core_record = core.record() if core is not None else None
    result = gate_result(failed or bool(core_record and core_record["status"] != "PASS"), args.linux_only)
    parts = {
        "win": "/".join(map(str, counts(win))) if win_job else "skipped",
        "linux": "/".join(map(str, counts(linux))) if linux else "no-output",
        "ruff": "ok" if not lint else f"{len(lint)}",
        "newline": "ok" if not newlines else f"{len(newlines)}",
        "scope": "ok" if not scope else f"{len(scope)}",
        "locked": "ok" if not locked else f"{len(locked)}",
        "parity": ("ok" if not parity else f"{len(parity)}") if win_job else "n/a",
    }
    sections = {
        "Lesson evidence": lesson_failures,
        "Windows failures": failing(win),
        "Linux failures": failing(linux),
        "Skipped on both systems": parity,
        "Out of scope": scope,
        "Locked files changed without approval": locked,
        "Ruff": lint,
        "Text write newlines": newlines,
        "Windows run": win_run,
        "Linux run": linux_run,
    }
    if core is not None:
        sections["Shared core"] = core.diagnoses()
    if no_linux:
        sections["Linux"] = ["no test output (container did not run?)"]
    (run / "gate_failures.md").write_text(
        failures_markdown(sections, {"Windows": win_text, "Linux": linux_text}), encoding="utf-8", newline="\n"
    )
    state = {
        "result": result,
        "head": _git(checkout, "rev-parse", "HEAD").strip(),
        "dirty": dirty,
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "checkout": checkout.as_posix(),
        **parts,
    }
    if core_record is not None:
        state["core"] = core_record
        evidence = {"commit": state["head"], "invocation": invocation, "core": core_record}
        temporary = generate_core.stage(evidence_path, (json.dumps(evidence) + "\n").encode())
        try:
            temporary.replace(evidence_path)
        finally:
            temporary.unlink(missing_ok=True)
        try:
            core_events.record(
                run,
                operation=invocation,
                head=state["head"],
                mode="check",
                success=core_record["status"] == "PASS",
                digests=core_record["digests"],
                changed=0,
                drift=[
                    {"role": item.role, "reason": item.reason, "path": item.path, "pending": item.pending}
                    for item in core.drift
                ],
            )
        except OSError:
            print("CORE instrumentation unavailable.", file=sys.stderr)
            audit_dir = ROOT / "runs/gate" if installed else state_dir
            core_events.note_failure(audit_dir, run=run.name, head=state["head"], operation=invocation)
    (state_dir / "last.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8", newline="\n")
    for warning in warnings:
        print(warning)
    if core_record is not None:
        for diagnosis in core.drift:
            print(diagnosis.line())
        if core.invalid:
            print(core.diagnoses()[0])
        print(core_gate.status_line(core_record))
    for failure in lesson_failures:
        print(failure)
    print(summary_line(result, parts))
    return 0 if result != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main(installed=ROOT == github_base.MAIN.resolve()))
