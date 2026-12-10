"""T3: trailing prose after Vibe's answer is dropped only when it cannot hide a finding."""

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
