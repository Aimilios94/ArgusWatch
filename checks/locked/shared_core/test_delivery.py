import re
from pathlib import Path

import pytest

from scripts import build_prompt, session_checks, shared_core, worker_review

ROOT = Path(__file__).resolve().parents[3]


def test_four_surfaces(tmp_path):
    def load(path):
        return shared_core.load_body(ROOT, path)

    assert load("CLAUDE.md") == "@AGENTS.md\n"
    assert "## Builder duties" in load("AGENTS.md")
    for path, action in zip(shared_core.PILOT_PATHS, ("Start", "Close"), strict=True):
        body = load(path)
        assert f"{action} the ArgusWatch pilot session" in body
        assert "Read AGENTS.md first" in body
        prompt, key = build_prompt.build("codex", body, [], [])
        assert prompt.count("## Guide (read first)") == 1
        assert "generated, do not edit" not in prompt
        assert not key

    brief, output = tmp_path / "brief.md", tmp_path / "prompt.md"
    brief.write_bytes(b"Task unique marker\n")
    assert build_prompt.main(["--for", "codex", str(brief), "--out", str(output)]) == 0
    prompt = output.read_text(encoding="utf-8")
    assert prompt.index("## Guide (read first)") < prompt.index("Implement the approved task")
    assert prompt.index("Implement the approved task") < prompt.index("Task unique marker")
    assert prompt.count("## Guide (read first)") == 1
    assert "generated, do not edit" not in prompt
    relay = load("docs/prompts/dot/checklist.md")
    assert all(f"Review checklist point {number}" in relay for number in (11, 12))
    assert "10. Mode comparison" in relay
    assert "exact words" in relay
    for path in ("start-session", "end-session", "review-gate"):
        assert load(f"docs/generated/claude/commands/{path}.md").startswith("---\n")


def test_anonymous_review(monkeypatch):
    diff = b"diff --git a/.claude/z b/.claude/z\n+ Vibe, Claude and Codex  \n\n"

    def run(command, *, stdout=None):
        if stdout is not None:
            stdout.write(diff)
            return None
        return type("Result", (), {"stdout": "a" * 40})()

    monkeypatch.setattr(session_checks, "tree", lambda *_: None)
    prompt = session_checks.review_prompt(run, "b" * 40)
    prose, code = prompt.split("\n\n## Code (verbatim)\n", 1)
    assert code == diff.decode() + "\n"
    assert not build_prompt.leaks(prose)
    assert prose.count("low | scripts/gate.py:295 | text") == 1
    assert prose.count("# Reviewer expertise") == 1
    assert worker_review.FORMAT_NOTE in prose
    assert "generated, do not edit" not in prose

    guide, brief, _ = shared_core.load_review(ROOT)
    text, key = build_prompt.assemble(
        "reviewer",
        guide,
        brief,
        ["New Provider then Claude Sonnet 5.5"],
        [],
        aliases={"new provider": "vibe", "claude sonnet 5.5": "claude"},
    )
    assert "New Provider" not in text and "Claude Sonnet 5.5" not in text
    assert key == {"Model A": "vibe", "Model B": "claude"}
    with pytest.raises(build_prompt.PromptError, match="model names left"):
        build_prompt.assemble("reviewer", guide, brief, ["xclaudex"], [])


def test_limits(tmp_path):
    pilot = shared_core.PILOT_PATHS[0]
    stamp = shared_core._stamp
    overhead = len(stamp(pilot, "x", {}, {}).data) - 1
    assert len(stamp(pilot, "é" * (3499 - overhead), {}, {}).data.decode()) == 3499
    with pytest.raises(shared_core.CoreError, match="3,500"):
        stamp(pilot, "é" * (3500 - overhead), {}, {})

    guide = tmp_path / "guide"
    assert build_prompt.bounded_expertise(("x" * 74 + "\n") * 40, "guide")
    for value in ("x" * 3001, "x\n" * 41):
        guide.write_bytes(value.encode())
        with pytest.raises(build_prompt.PromptError):
            build_prompt.check_expertise(guide)

    path = tmp_path / pilot
    path.parent.mkdir(parents=True)
    raw = (ROOT / pilot).read_bytes()
    path.write_bytes(re.sub(rb"sha256=.", b"sha256=X", raw, count=1))
    with pytest.raises(shared_core.CoreError, match="invalid generated header"):
        shared_core.load_body(tmp_path, pilot)
