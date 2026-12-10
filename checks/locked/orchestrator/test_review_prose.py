"""T3: trailing prose after Vibe's answer is dropped only when it cannot hide a finding."""

import base64
import json
import subprocess

import pytest

from scripts import session_checks as checks
from scripts import worker_review


@pytest.mark.parametrize(
    ("output", "answer", "dropped"),
    [
        ("NO FINDINGS\n\nThe diff looks good to me.", "NO FINDINGS\n", ["The diff looks good to me."]),
        ("low | a.py:1 | typo\r\nThat is all.\r\n", "low | a.py:1 | typo\n", ["That is all."]),
        (
            "SEVERITY: low | a.py:1 | typo\nmedium | b.py:2 | unsafe\n\nLet me know if you need more.",
            "SEVERITY: low | a.py:1 | typo\nmedium | b.py:2 | unsafe\n",
            ["Let me know if you need more."],
        ),
    ],
)
def test_harmless_trailing_prose_is_dropped(output, answer, dropped):
    assert worker_review.strip_trailing_prose(output, checks.FINDING) == (answer, dropped)
    assert checks.verdict(answer)[0] is True


@pytest.mark.parametrize(
    "output",
    [
        "NO FINDINGS\nOne High risk remains.",
        "NO FINDINGS\nThis is a critical path.",
        "NO FINDINGS\nThe highest risk remains.",
        "NO FINDINGS\nThis is critically unsafe.",
        "NO FINDINGS\nLower the timeout.",
        "low | a.py:1 | typo\nAlso a medium concern elsewhere.",
        "NO FINDINGS\nSee scripts/gate.py:12 for a possible issue.",
        "NO FINDINGS\nCheck gate.py:0.",
        "low | a.py:1 | typo\nsummary\nmedium | b.py:2 | unsafe",
        "Here are my findings:\nlow | a.py:1 | typo",
        "The diff looks fine.",
        "NO FINDINGS",
        "low | a.py:1 | typo\n",
        "",
    ],
)
def test_doubtful_or_clean_output_is_kept_unchanged(output):
    assert worker_review.strip_trailing_prose(output, checks.FINDING) == (output, [])


def test_kept_prose_still_fails_the_verdict():
    output = "NO FINDINGS\nOne high risk remains."
    kept, _ = worker_review.strip_trailing_prose(output, checks.FINDING)
    assert checks.verdict(kept)[0] is False


def test_prompt_asks_for_finding_lines_only():
    assert "only finding lines or exactly NO FINDINGS" in worker_review.FORMAT_NOTE


def test_severity_fragments_inside_words_do_not_keep_prose():
    remark = "The workflow follows the flowchart."
    assert worker_review.strip_trailing_prose(f"NO FINDINGS\n{remark}", checks.FINDING) == (
        "NO FINDINGS\n",
        [remark],
    )


def test_closing_remarks_keep_the_last_finding():
    findings = "low | a.py:1 | typo\nSEVERITY: high | b.py:2 | unsafe\n"
    remarks = ["Thank you for the context.", "That concludes my review."]
    output = findings + "\n".join(remarks) + "\n"
    answer, dropped = worker_review.strip_trailing_prose(output, checks.FINDING)
    assert (answer, dropped) == (findings, remarks)
    assert checks.verdict(answer) == (True, {"high": 1, "medium": 0, "low": 1})


def test_worker_filters_trailing_prose_before_the_verdict(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(checks, "review_prompt", lambda run, commit: "Review this diff.")
    monkeypatch.setattr(checks, "worktrees", lambda run: {})
    help_text = (
        b"--worktree --approval-policy ask --enabled-tools --thinking medium --prompt-file "
        b"--max-turns --max-price --max-tokens --time-limit --output-dir"
    )
    finding = b"low | a.py:1 | typo\n"
    closing = b"Thank you for the context."

    def docker(command, *, input, **kwargs):
        request = json.loads(input)
        output = help_text if request["command"] == ["vibe", "--help"] else finding + closing + b"\n"
        data = {"exit": 0, "stdout": base64.b64encode(output).decode("ascii"), "stderr": "", "export": {}}
        return subprocess.CompletedProcess(command, 0, json.dumps(data).encode("ascii"))

    commit = "a" * 40
    launch = worker_review.worker_runner(checks, commit, docker)

    def run(command, **kwargs):
        return launch(command, env={}, **kwargs)

    completed, _ = checks.review(run, commit, tmp_path)

    assert (tmp_path / "review_output.txt").read_bytes() == finding
    assert completed is True
    assert closing.decode("ascii") in capsys.readouterr().err
