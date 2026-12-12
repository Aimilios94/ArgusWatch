import shutil
import tomllib
from dataclasses import replace
from pathlib import Path

import pytest

from scripts import shared_core

CORE = Path(__file__).resolve().parents[3] / "shared_core"


@pytest.fixture
def core(tmp_path):
    return shutil.copytree(CORE, tmp_path / "shared_core")


def edit(path, old, new):
    original = path.read_text(encoding="utf-8")
    assert old in original
    path.write_text(original.replace(old, new, 1), encoding="utf-8", newline="\n")


def records(core):
    with (core / "index.toml").open("rb") as stream:
        return tomllib.load(stream)["sections"]


def test_profiles_and_role_coverage(core):
    roster = shared_core.load_roster(core)
    assert set(roster) == {"builder", "coder", "reviewer", "relay"}
    assert [(entry.model, entry.effort) for entry in roster["builder"].values()] == [
        ("Claude Sonnet 5.5", "medium"),
        ("Claude Opus 5.5", "medium"),
    ]
    assert [(entry.model, entry.effort) for entry in roster["coder"].values()] == [
        ("gpt-6.3-astra", "high"),
        ("gpt-6.2-sol", "medium"),
    ]
    assert (roster["reviewer"]["default"].model, roster["reviewer"]["default"].effort) == ("Mistral Large 4", "medium")
    assert roster["relay"]["default"].transport == "dot-handoff"
    assert roster["relay"]["default"].model is None

    sections = records(core)
    assert len({section["id"] for section in sections}) == len(sections)
    assert len({(section["source"], section["section"]) for section in sections}) == len(sections)
    for section in sections:
        assert section["applicability"].keys() == roster.keys()
        assert all(section["applicability"].values())
        assert section["level"] in (1, 2, 3)
        source = (core / section["source"]).read_text(encoding="utf-8")
        if section["section"] != "document":
            assert sum(line.lstrip("# ") == section["section"] for line in source.splitlines()) == 1
    assert (core / "relay/checklist.md").is_file()
    assert [section["targets"] for section in sections if section["source"] == "relay/checklist.md"] == [
        ["docs/prompts/dot/checklist.md"]
    ]


def reviewer_fixture(core, family, model):
    adapter = core / "adapters/fixture.toml"
    shutil.copyfile(core / "adapters/vibe.toml", adapter)
    edit(adapter, 'family = "vibe"', f'family = "{family}"')
    edit(adapter, 'transport = "vibe-worker"', 'transport = "fixture-review"')
    edit(adapter, '"Mistral Large 4" = ["mistral-large-4"]', f'"{model}" = []')
    edit(core / "roster.toml", 'adapter = "vibe", model = "Mistral Large 4"', f'adapter = "fixture", model = "{model}"')
    transport = replace(shared_core.TRUSTED_TRANSPORTS["vibe-worker"], family=family, models=frozenset({model}))
    return {**shared_core.TRUSTED_TRANSPORTS, "fixture-review": transport}


def test_swap_reviewer(core):
    before_assignments = shared_core.load_roster(core)
    before_sections = records(core)
    duties = core / "roles/reviewer.md"
    before_duties = duties.read_bytes()
    before_roster = (core / "roster.toml").read_text(encoding="utf-8").splitlines()
    transports = reviewer_fixture(core, "fixture", "fixture-model")
    after_assignments = shared_core.load_roster(core, transports=transports)
    after_roster = (core / "roster.toml").read_text(encoding="utf-8").splitlines()
    assert len(before_roster) == len(after_roster)
    assert sum(old != new for old, new in zip(before_roster, after_roster, strict=True)) == 1
    assert after_assignments["reviewer"]["default"].model == "fixture-model"
    assert after_assignments["reviewer"]["default"].transport == "fixture-review"
    assert {role for role in before_assignments if before_assignments[role] != after_assignments[role]} == {"reviewer"}
    assert duties.read_bytes() == before_duties
    assert records(core) == before_sections
    assert next(row for row in before_sections if row["id"] == "reviewer-duties")["targets"] == [
        "docs/prompts/reviewer/review.md"
    ]


@pytest.mark.parametrize(
    ("path", "old", "new", "error"),
    [
        ("roster.toml", "relay =", "unknown =", "missing or unknown fields"),
        ("roster.toml", "version = 1", "version = 1\nversion = 1", "invalid TOML"),
        ("roster.toml", "version = 1", "version = true", "unsupported version"),
        ("roster.toml", 'adapter = "vibe"', 'adapter = "../vibe"', "unsafe adapter name"),
        ("roster.toml", "gpt-6.2-sol/medium", "gpt-6.2-sol/high/extra", "invalid implementation"),
        ("roster.toml", 'effort = "script"', 'effort = "high"', "unsupported effort"),
        ("adapters/vibe.toml", '"vibe-worker"', '"unknown"', "unavailable transport"),
        ("adapters/vibe.toml", '["reviewer"]', '["reviewer", "builder"]', "unsupported role"),
        ("adapters/vibe.toml", '"read-only"', '"write-file"', "unsafe delivery or capabilities"),
        ("adapters/vibe.toml", '"anonymous-prompt", ', "", "unsafe delivery or capabilities"),
        ("adapters/vibe.toml", 'script = "medium"', 'script = "high"', "unsupported effort mapping"),
        ("adapters/vibe.toml", '["mistral-large-4"]', '["OpenAI"]', "conflicting families"),
        ("adapters/vibe.toml", '"Mistral Large 4" =', '"unregistered" =', "unsupported transport model"),
    ],
)
def test_reject_invalid_assignment(core, path, old, new, error):
    edit(core / path, old, new)
    with pytest.raises(shared_core.CoreError, match=error):
        shared_core.load_roster(core)


def test_reject_reviewer_from_coder_family(core):
    transports = reviewer_fixture(core, "codex", "other-codex-model")
    with pytest.raises(shared_core.CoreError, match="coder's model family"):
        shared_core.load_roster(core, transports=transports, author_role="builder")


def test_reject_reviewer_override_to_actual_author(core):
    transports = reviewer_fixture(core, "claude", "other-claude-model")
    adapter = core / "adapters/fixture.toml"
    edit(adapter, "[models]", '[models]\n"Claude Opus 5.5" = ["the author"]')
    transports["fixture-review"] = replace(
        transports["fixture-review"], models=frozenset({"other-claude-model", "Claude Opus 5.5"})
    )
    assert shared_core.load_roster(core, transports=transports, author_role="builder")["reviewer"]["default"].model == (
        "other-claude-model"
    )
    with pytest.raises(shared_core.CoreError, match="author's model"):
        shared_core.load_roster(
            core, transports=transports, author_role="builder", overrides={"reviewer": ("THE AUTHOR", "script")}
        )


def test_refuse_unverifiable_task_override(core):
    with pytest.raises(shared_core.CoreError, match="unverifiable model"):
        shared_core.load_roster(core, overrides={"coder": ("unverified", "medium")})
    assignment = shared_core.load_roster(core, overrides={"coder": ("SOL", "medium")})["coder"]["task"]
    assert assignment.model == "gpt-6.2-sol"
