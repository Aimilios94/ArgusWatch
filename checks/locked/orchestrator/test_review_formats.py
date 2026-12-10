"""T2: the review parser accepts findings with or without the SEVERITY prefix; failures keep the raw text."""

import sys
from unittest.mock import Mock

import pytest

from scripts import session_checks as checks
from scripts import worker_review


@pytest.mark.parametrize(
    ("output", "valid", "low", "medium"),
    [
        ("SEVERITY: low | a.py:1 | typo", True, 1, 0),
        ("low | a.py:1 | typo", True, 1, 0),
        ("medium | a.py:2 | unsafe", True, 0, 1),
        ("SEVERITY: low | a.py:1 | typo\nmedium | b.py:2 | unsafe", True, 1, 1),
        ("NO FINDINGS", True, 0, 0),
        ("# Findings\nlow | a.py:1 | typo", False, 1, 0),
        ("low | a.py | no line", False, 0, 0),
        ("note | a.py:1 | typo", False, 0, 0),
        ("NO FINDINGS\nlow | a.py:1 | typo", False, 1, 0),
        ("low | scripts/gate.py:295 (run_linux) | handler unguarded", True, 1, 0),
        ("SEVERITY: medium | scripts/gate.py:31-34 | two copies", True, 0, 1),
        ("low | scripts/worker_review.py (launch) | no line", False, 0, 0),
    ],
)
def test_verdict_accepts_both_formats(output, valid, low, medium):
    ok, counts = checks.verdict(output)
    assert ok is valid
    assert (counts["low"], counts["medium"]) == (low, medium)


def test_tail_is_short_printable_and_ends_at_the_end():
    text = "\n".join(f"line {number}" for number in range(2000)) + "\x1b[31m\x00end"
    out = checks.tail(text, 100)
    assert len(out) <= 100 and out.endswith("[31mend") and "\x1b" not in out and "\x00" not in out
    assert checks.tail(None) == "" and checks.tail(b"caf\xc3\xa9\r\nok") == "café\nok"


def test_show_tail_writes_a_host_file_and_stderr(tmp_path, capsys):
    checks.show_tail(tmp_path, "boom")
    assert (tmp_path / "gate_tail.txt").read_text() == "boom\n"
    assert "boom" in capsys.readouterr().err
    checks.show_tail(tmp_path / "missing", "")
    assert not (tmp_path / "missing").exists()


def test_raw_review_is_printed_and_cut(tmp_path):
    shown = []
    (tmp_path / "review_output.txt").write_text("low | a.py:1 | typo\n" + "x" * 10_000, encoding="utf-8", newline="\n")
    worker_review.show_raw_review(tmp_path, shown.append)
    assert shown[0].startswith("Raw review output") and "low | a.py:1 | typo" in shown[0]
    assert len(shown[0]) < worker_review.RAW_LIMIT + 200


def test_raw_review_is_silent_without_output(tmp_path):
    shown = []
    worker_review.show_raw_review(tmp_path, shown.append)
    (tmp_path / "review_output.txt").write_text("  \n", encoding="utf-8", newline="\n")
    worker_review.show_raw_review(tmp_path, shown.append)
    assert shown == []


def test_tail_prints_on_a_greek_console(tmp_path, monkeypatch):
    import io

    raw = io.BytesIO()
    console = io.TextIOWrapper(raw, encoding="cp1253", errors="strict")
    monkeypatch.setattr("sys.stderr", console)
    checks.show_tail(tmp_path, "\u2502 box drawing \u2514 and \u00e9\u03b1")
    console.flush()
    assert b"box drawing" in raw.getvalue()
    assert "\u2502" in (tmp_path / "gate_tail.txt").read_text(encoding="utf-8")


def test_worker_review_prompt_states_the_line_format():
    assert "low | scripts/gate.py:295 | text" in worker_review.FORMAT_NOTE
    assert "file:line" in worker_review.FORMAT_NOTE


def test_verdict_rejects_line_zero():
    assert checks.verdict("low | file.py:0 | typo") == (False, {"high": 0, "medium": 0, "low": 0})


def test_verdict_accepts_and_counts_a_high_finding():
    assert checks.verdict("high | file.py:1 | unsafe") == (True, {"high": 1, "medium": 0, "low": 0})


def test_failed_worker_review_prints_the_raw_review(tmp_path, monkeypatch, capsys):
    commit = "a" * 40
    directory = tmp_path / "runs" / "host" / commit
    directory.mkdir(parents=True)
    raw = b"# Findings\nhigh | file.py:1 | unsafe\n"
    (directory / "review_output.txt").write_bytes(raw)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(worker_review, "MAIN", tmp_path)
    monkeypatch.setattr(sys, "argv", ["worker_review.py", "--branch", "chore/fix", "--commit", commit])
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr(checks, "BRIEF", checks.BRIEF)
    monkeypatch.setattr(worker_review, "mounts_verified", Mock())
    monkeypatch.setattr(checks, "main", Mock(return_value=1))

    assert worker_review.main() == 1
    printed = capsys.readouterr().out
    assert printed.startswith("Raw review output")
    assert printed.endswith(raw.decode("ascii"))
