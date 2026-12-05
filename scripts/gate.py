"""The check gate: one command, one result line.

    sh scripts/gate.sh  [options] [-- PYTEST_ARGS...]      (Git Bash)
    scripts\\gate.ps1    [options] [-- PYTEST_ARGS...]      (PowerShell)

Runs the whole suite on the Windows host and on Linux in the throwaway test container (scripts/linux_tests.sh), ruff
on the changed Python files, a scope check, a locked-folder check and skip parity (a test skipped on both systems
fails the gate). Writes <run>/gate_failures.md (for Codex), <run>/gate_win.txt, <run>/gate_linux.txt and
<checkout>/runs/gate/last.json (read by the Stop hook), and prints one line:

    GATE PASS|FAIL|PARTIAL win=P/F/S linux=P/F/S ruff=ok scope=ok locked=ok parity=ok

--linux-only skips the Windows run (always use it for Codex code before Vibe's review); the result is then PARTIAL,
never PASS.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from fnmatch import fnmatch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCKED = "checks/locked/"
MAX_FAILURE_LINES = 400
_RESULT = re.compile(r"^(?P<id>\S.*?::.*?) (?P<status>PASSED|FAILED|SKIPPED|ERROR|XFAIL|XPASS)\b")
_COLLECT_ERROR = re.compile(r"^ERROR (?P<id>\S+)(?: - .*)?$")


def parse_pytest(text: str) -> dict[str, str]:
    """Map test id -> status from `pytest -v` output; collection errors count as ERROR."""
    results: dict[str, str] = {}
    for line in text.splitlines():
        if match := _RESULT.match(line):
            results.setdefault(match["id"], match["status"])
        elif (match := _COLLECT_ERROR.match(line)) and "::" not in match["id"]:
            results[match["id"]] = "ERROR"
    return results


def counts(results: dict[str, str]) -> tuple[int, int, int]:
    passed = sum(status in ("PASSED", "XFAIL") for status in results.values())
    failed = sum(status in ("FAILED", "ERROR", "XPASS") for status in results.values())
    skipped = sum(status == "SKIPPED" for status in results.values())
    return passed, failed, skipped


def scope_violations(changed: list[str], scope: list[str]) -> list[str]:
    if not scope:
        return []
    return [path for path in changed if not any(fnmatch(path, pattern) for pattern in scope)]


def locked_violations(changed: list[str], allowed: list[str]) -> list[str]:
    allowed_set = {path.replace("\\", "/") for path in allowed}
    return [path for path in changed if path.startswith(LOCKED) and path not in allowed_set]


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
    return subprocess.run(["git", "-C", str(checkout), *args], capture_output=True, text=True, check=True).stdout


def changed_files(checkout: Path, base: str) -> tuple[list[str], bool]:
    """Files changed since the merge base with `base`, plus uncommitted ones; and whether the tree is dirty."""
    committed = _git(checkout, "diff", "--name-only", f"{base}...HEAD").splitlines()
    dirty = [
        line[3:].split(" -> ")[-1]
        for line in _git(checkout, "status", "--porcelain", "--untracked-files=all").splitlines()
        if not line[3:].startswith("runs/")
    ]
    return sorted(set(committed) | set(dirty)), bool(dirty)


def _is_linux_venv(venv: Path) -> bool:
    # bin/python is a Linux symlink that Windows can't stat; the folders are enough.
    return (venv / "bin").is_dir() and not (venv / "Scripts").is_dir()


def _venv_is_linux(checkout: Path) -> bool:
    return _is_linux_venv(checkout / ".venv")


def _linux_venv(checkout: Path) -> str:
    return ".venv-linux" if _is_linux_venv(checkout / ".venv-linux") else ".venv"


def run_windows(checkout: Path, out: Path, pytest_args: list[str]) -> str:
    command = ["uv", "run", "--frozen", "pytest", "-v", "-rfE", "--tb=short", "-p", "no:cacheprovider"]
    proc = subprocess.run(
        [*command, "--continue-on-collection-errors", *pytest_args],
        cwd=checkout,
        capture_output=True,
        text=True,
        check=False,
    )
    out.write_text(proc.stdout + proc.stderr, encoding="utf-8")
    return out.read_text(encoding="utf-8")


def run_linux(checkout: Path, out: Path, pytest_args: list[str]) -> str:
    env = {**os.environ, "ARGUS_CHECKOUT": checkout.as_posix(), "ARGUS_VENV": _linux_venv(checkout)}
    args = ["-v", "-rfE", "--tb=short", "--continue-on-collection-errors", *pytest_args]
    subprocess.run(["sh", str(ROOT / "scripts" / "linux_tests.sh"), out.as_posix(), *args], env=env, check=False)
    return out.read_text(encoding="utf-8") if out.exists() else ""


def ruff(checkout: Path, files: list[str]) -> list[str]:
    python = [path for path in files if path.endswith(".py") and (checkout / path).exists()]
    if not python:
        return []
    problems = []
    for command in (["check", "--output-format", "concise"], ["format", "--check"]):
        proc = subprocess.run(
            [sys.executable, "-m", "ruff", *command, *python], cwd=checkout, capture_output=True, text=True, check=False
        )
        if proc.returncode:
            problems += [line for line in proc.stdout.splitlines() if line.strip()][:50]
    return problems


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    pytest_args: list[str] = []
    if "--" in argv:
        cut = argv.index("--")
        argv, pytest_args = argv[:cut], argv[cut + 1 :]
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--checkout", type=Path, default=ROOT)
    parser.add_argument("--base", default="master")
    parser.add_argument("--scope", nargs="*", default=[], help="globs every changed file must match")
    parser.add_argument("--allow-locked", nargs="*", default=[], help="locked files approved to change")
    parser.add_argument("--linux-only", action="store_true", help="no Windows run (Codex code before Vibe)")
    parser.add_argument("--run", type=Path, help="folder for the outputs (default <checkout>/runs/gate)")
    args = parser.parse_args(argv)

    checkout = args.checkout.resolve()
    run = (args.run or checkout / "runs" / "gate").resolve()
    run.mkdir(parents=True, exist_ok=True)
    if not args.linux_only and _venv_is_linux(checkout):
        print("GATE FAIL this checkout has a Linux .venv; use --linux-only here (Windows runs happen after Vibe)")
        return 2

    changed, dirty = changed_files(checkout, args.base)
    scope = scope_violations(changed, args.scope)
    locked = locked_violations(changed, args.allow_locked)
    lint = ruff(checkout, changed)

    with ThreadPoolExecutor(max_workers=2) as pool:
        linux_job = pool.submit(run_linux, checkout, run / "gate_linux.txt", pytest_args)
        win_job = None if args.linux_only else pool.submit(run_windows, checkout, run / "gate_win.txt", pytest_args)
        linux_text = linux_job.result()
        win_text = win_job.result() if win_job else ""
    linux = parse_pytest(linux_text)
    win = parse_pytest(win_text) if win_job else {}
    parity = [] if args.linux_only else parity_violations(win, linux)

    def failing(results: dict[str, str]) -> list[str]:
        return sorted(test for test, status in results.items() if status in ("FAILED", "ERROR", "XPASS"))

    no_linux = not linux
    no_win = bool(win_job) and not win
    failed = bool(scope or locked or lint or parity or failing(linux) or failing(win) or no_linux or no_win)
    result = gate_result(failed, args.linux_only)
    parts = {
        "win": "/".join(map(str, counts(win))) if win_job else "skipped",
        "linux": "/".join(map(str, counts(linux))) if linux else "no-output",
        "ruff": "ok" if not lint else f"{len(lint)}",
        "scope": "ok" if not scope else f"{len(scope)}",
        "locked": "ok" if not locked else f"{len(locked)}",
        "parity": ("ok" if not parity else f"{len(parity)}") if win_job else "n/a",
    }
    sections = {
        "Windows failures": failing(win),
        "Linux failures": failing(linux),
        "Skipped on both systems": parity,
        "Out of scope": scope,
        "Locked files changed without approval": locked,
        "Ruff": lint,
    }
    if no_linux:
        sections["Linux"] = ["no test output (container did not run?)"]
    (run / "gate_failures.md").write_text(
        failures_markdown(sections, {"Windows": win_text, "Linux": linux_text}), encoding="utf-8"
    )
    state = {
        "result": result,
        "head": _git(checkout, "rev-parse", "HEAD").strip(),
        "dirty": dirty,
        "time": datetime.now(UTC).isoformat(timespec="seconds"),
        "checkout": checkout.as_posix(),
        **parts,
    }
    state_dir = checkout / "runs" / "gate"
    state_dir.mkdir(parents=True, exist_ok=True)
    (state_dir / "last.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    print(summary_line(result, parts))
    return 0 if result != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())
