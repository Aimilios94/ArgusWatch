"""Keep agent edit grants in AGENTS.md outside the repository fences."""

import re
from fnmatch import fnmatchcase
from itertools import takewhile
from pathlib import Path, PurePosixPath
from posixpath import normpath

import pytest

ROOT = Path(__file__).resolve().parents[3]
FENCED = tuple(map(PurePosixPath, (".claude/", ".vibe/", "checks/locked/", ".env")))
GRANT = re.compile(
    r"\bmay\s+(?:edit|write|change|create)\s*:?\s*"
    r"(?P<paths>`[^`\n]+`(?:(?:\s*,\s*(?:(?:and|or)\s+)?|\s+(?:and|or)\s+)`[^`\n]+`)*)",
    re.IGNORECASE,
)
OWNER = re.compile(r"\b(?:owner|user)\s+$", re.IGNORECASE)


def fenced_grants(text):
    violations = []
    for grant in GRANT.finditer(text):
        if OWNER.search(text[: grant.start()]):
            continue
        for raw in re.findall(r"`([^`]+)`", grant["paths"]):
            path = PurePosixPath(normpath(raw.replace("\\", "/").casefold().lstrip("/")))
            # A recursive glob can reach any descendant of its fixed prefix.
            prefix = tuple(takewhile(lambda part: part != "**", path.parts))
            if any(all(fnmatchcase(part, glob) for part, glob in zip(fence.parts, prefix)) for fence in FENCED):
                violations.append(raw)
    return violations


def test_agents_md_grants_no_edits_to_fenced_paths():
    assert fenced_grants((ROOT / "AGENTS.md").read_text(encoding="utf-8")) == []


def test_old_rule_13_grant_is_flagged():
    old_rule = (
        "Claude Code may edit `.claude/commands/**` with the file tools (here and in worktrees); "
        "the rest of `.claude/` stays fenced."
    )
    assert fenced_grants(old_rule) == [".claude/commands/**"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Codex may write `checks`.", ["checks"]),
        ("Codex may write `checks/*`.", ["checks/*"]),
        ("Claude Code may change `.vibe/config.toml`.", [".vibe/config.toml"]),
        ("Codex may create `docs/notes.md`, `checks/locked/` or `.env`.", ["checks/locked/", ".env"]),
        ("Codex may edit `checks/proposed/**` and `.env.example`.", []),
        ("Only the owner may change `.claude/` by running `Copy-Item`.", []),
        ("After approval, the builder runs `git mv checks/proposed/a.py checks/locked/a.py`.", []),
    ],
)
def test_edit_grant_wording(text, expected):
    assert fenced_grants(text) == expected
