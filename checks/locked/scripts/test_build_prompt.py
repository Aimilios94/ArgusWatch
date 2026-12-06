"""Contract: scripts/build_prompt.py (PLAN v2 point 25, prompts for Codex and Vibe).

build(role, brief, attach, code) -> (prompt, key). role "codex" puts docs/learning/expertise/codex.md first;
"reviewer" and "judge" put docs/learning/expertise/reviewer.md first and replace model and tool names with
"Model A", "Model B", ... (one letter per family: claude, codex, vibe) in the guide, the brief and every attachment;
key maps letter -> family. Code attachments stay verbatim. An expertise file over 40 lines or 3,000 characters is
refused (PromptError). CLI: --key is required for anonymous prompts.
"""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("build_prompt", ROOT / "scripts" / "build_prompt.py")
bp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bp)

NAMES = [
    "Claude Code",
    "Claude",
    "Opus",
    "Sonnet",
    "Haiku",
    "Anthropic",
    "Codex",
    "gpt-6.2-astra",
    "ChatGPT",
    "OpenAI",
    "astra",
    "Vibe",
    "Mistral",
    "Devstral",
]
BRIEF = "Codex (gpt-6.2-astra high) wrote this diff; Claude judged it; Vibe reviewed it before. Opus and Mistral."


def test_codex_prompt_starts_with_its_guide():
    prompt, key = bp.build("codex", "Do the task.", [], [])
    guide = (ROOT / "docs/learning/expertise/codex.md").read_text(encoding="utf-8").strip()
    assert prompt.index(guide.splitlines()[0]) < prompt.index("Do the task.")
    assert key == {}


@pytest.mark.parametrize("role", ["reviewer", "judge"])
def test_anonymous_prompts_name_no_model(role):
    finding = "Vibe flagged it; Sonnet and Haiku agreed; ChatGPT, Anthropic, Devstral, Claude Code disagreed."
    prompt, key = bp.build(role, BRIEF, [finding], [])
    lowered = prompt.lower()
    for name in NAMES:
        assert name.lower() not in lowered.replace("model ", ""), name
    assert set(key.values()) == {"claude", "codex", "vibe"}
    assert sorted(key) == ["Model A", "Model B", "Model C"]
    guide = (ROOT / "docs/learning/expertise/reviewer.md").read_text(encoding="utf-8").strip()
    assert bp.anonymize(guide.splitlines()[0], {}) in prompt


def test_same_family_same_letter():
    key = {}
    text = bp.anonymize("Codex then gpt-6.2-sol then OpenAI; Claude then Opus.", key)
    assert text == "Model A then Model A then Model A; Model B then Model B."


def test_code_attachments_stay_verbatim():
    code = "_PROTECTED = {'.git', '.claude', '.vibe', '.codex'}  # Claude"
    prompt, _ = bp.build("reviewer", BRIEF, [], [code])
    assert code in prompt


def test_oversized_guide_is_refused(tmp_path, monkeypatch):
    big = tmp_path / "reviewer.md"
    big.write_text("line\n" * 41, encoding="utf-8")
    monkeypatch.setitem(bp.EXPERTISE, "reviewer", big)
    with pytest.raises(bp.PromptError):
        bp.build("reviewer", BRIEF, [], [])


def test_cli_writes_prompt_and_key(tmp_path):
    brief = tmp_path / "brief.md"
    brief.write_text(BRIEF, encoding="utf-8")
    out, key = tmp_path / "prompt.md", tmp_path / "key.json"
    assert bp.main(["--for", "reviewer", str(brief), "--out", str(out), "--key", str(key)]) == 0
    assert "Model A" in out.read_text(encoding="utf-8")
    assert set(json.loads(key.read_text(encoding="utf-8")).values()) == {"claude", "codex", "vibe"}
    with pytest.raises(SystemExit):
        bp.main(["--for", "judge", str(brief), "--out", str(out)])
