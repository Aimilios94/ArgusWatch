"""Contract: scripts/gate.py (PLAN v2 point 20, the check gate).

Pure helpers: parse_pytest(text) -> {test id: status} from `pytest -v` output (collection errors -> "ERROR");
counts(results) -> (passed, failed, skipped); scope_violations(changed, globs); locked_violations(changed, allowed);
parity_violations(win, linux) -> tests skipped on both systems; gate_result(failed, linux_only) -> PASS / FAIL /
PARTIAL; summary_line(result, parts) -> one line "GATE <result> k=v ..."; failures_markdown(sections, outputs)
-> capped markdown. A Linux-only gate is never PASS.
run_problems(text, returncode) -> reasons a pytest run can't be trusted: exit code outside {0, 1}, no final summary
line, or result lines that disagree with that summary (counted per line, so a teardown ERROR after PASSED is fine).
ruff(checkout, files) -> problems; a ruff that did not run is a problem, never "ok".
"""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("gate", ROOT / "scripts" / "gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)

VERBOSE = """\
checks/locked/a/test_x.py::test_one PASSED                                [ 10%]
checks/locked/a/test_x.py::test_two[case with space] FAILED              [ 20%]
checks/locked/a/test_x.py::test_three SKIPPED (requires Linux)           [ 30%]
checks/locked/a/test_x.py::test_four XFAIL (known)                       [ 40%]
checks/locked/b/test_y.py::test_five ERROR                               [ 50%]
ERROR checks/locked/mcp/test_git.py
FAILED checks/locked/a/test_x.py::test_two[case with space] - AssertionError
"""


def test_parse_pytest_statuses():
    results = gate.parse_pytest(VERBOSE)
    assert results == {
        "checks/locked/a/test_x.py::test_one": "PASSED",
        "checks/locked/a/test_x.py::test_two[case with space]": "FAILED",
        "checks/locked/a/test_x.py::test_three": "SKIPPED",
        "checks/locked/a/test_x.py::test_four": "XFAIL",
        "checks/locked/b/test_y.py::test_five": "ERROR",
        "checks/locked/mcp/test_git.py": "ERROR",
    }
    assert gate.counts(results) == (2, 3, 1)


def test_printed_text_is_not_a_result():
    text = "checks/locked/a/test_x.py::test_one PASSED\nsome::thing PASSED because of x\n"
    assert gate.parse_pytest(text) == {}


def test_teardown_error_wins_over_pass():
    text = "t.py::test_a PASSED  [ 50%]\nt.py::test_a ERROR  [ 50%]\n"
    assert gate.parse_pytest(text) == {"t.py::test_a": "ERROR"}


FINISHED = """\
t.py::test_a PASSED  [ 33%]
t.py::test_b FAILED  [ 66%]
t.py::test_c SKIPPED (why)  [100%]
=========== 1 failed, 1 passed, 1 skipped, 2 deselected in 3.21s ===========
"""


def test_finished_run_is_trusted():
    assert gate.run_problems(FINISHED, 1) == []
    assert gate.pytest_summary(FINISHED) == {"failed": 1, "passed": 1, "skipped": 1, "deselected": 2}


@pytest.mark.parametrize("code", [2, 3, 4, 5, None, -9])
def test_bad_exit_code_is_a_problem(code):
    assert gate.run_problems(FINISHED, code)


def test_interrupted_run_without_summary_is_a_problem():
    text = "t.py::test_a PASSED  [ 50%]\nKeyboardInterrupt\n"
    assert any("summary" in problem for problem in gate.run_problems(text, 1))


def test_counts_must_match_the_summary():
    text = FINISHED.replace("1 failed, 1 passed", "1 failed, 2 passed")
    assert any("passed" in problem for problem in gate.run_problems(text, 1))


def test_teardown_error_keeps_the_summary_consistent():
    text = "t.py::test_a PASSED  [ 50%]\nt.py::test_a ERROR  [ 50%]\n===== 1 passed, 1 error in 0.10s =====\n"
    assert gate.run_problems(text, 1) == []


def test_missing_ruff_is_never_ok(tmp_path, monkeypatch):
    (tmp_path / "x.py").write_text("x = 1\n", encoding="utf-8")

    def broken(*args, **kwargs):
        return subprocess.CompletedProcess(args, 1, stdout="", stderr="No module named ruff")

    monkeypatch.setattr(gate.subprocess, "run", broken)
    problems = gate.ruff(tmp_path, ["x.py"])
    assert problems and "did not run" in problems[0]


def test_scope():
    changed = ["scripts/gate.py", "docs/learning/findings.md", "backend/app/x.py"]
    assert gate.scope_violations(changed, []) == []
    assert gate.scope_violations(changed, ["scripts/*", "docs/learning/*"]) == ["backend/app/x.py"]


def test_locked_folder():
    changed = ["checks/locked/mcp/test_paths.py", "checks/locked/mcp/conftest.py", "checks/proposed/x.py"]
    assert gate.locked_violations(changed, ["checks/locked/mcp/test_paths.py"]) == ["checks/locked/mcp/conftest.py"]
    assert gate.locked_violations(changed, []) == changed[:2]


def test_skip_parity():
    win = {"t::a": "SKIPPED", "t::b": "SKIPPED", "t::c": "PASSED"}
    linux = {"t::a": "SKIPPED", "t::b": "PASSED", "t::c": "SKIPPED"}
    assert gate.parity_violations(win, linux) == ["t::a"]


@pytest.mark.parametrize(
    "failed,linux_only,expected",
    [(False, False, "PASS"), (True, False, "FAIL"), (False, True, "PARTIAL"), (True, True, "FAIL")],
)
def test_result(failed, linux_only, expected):
    assert gate.gate_result(failed, linux_only) == expected


def test_one_line_summary():
    line = gate.summary_line("PASS", {"win": "10/0/1", "linux": "11/0/0", "ruff": "ok"})
    assert line == "GATE PASS win=10/0/1 linux=11/0/0 ruff=ok"
    assert "\n" not in line


def test_failures_file_is_capped_and_points_to_full_output():
    text = gate.failures_markdown(
        {"Linux failures": [f"t::{i}" for i in range(1000)], "Empty": []},
        {"Linux": "x\n= FAILURES =\nboom\n"},
    )
    lines = text.splitlines()
    assert len(lines) <= gate.MAX_FAILURE_LINES + 2
    assert "## Empty" not in text and "## Linux failures" in text
    assert "gate_*.txt" in lines[-1]
