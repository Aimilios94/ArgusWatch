"""MVP item 1: MAP.md and a role card per agent."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
CARDS = ROOT / "backend" / "app" / "agents" / "cards"
MAP_LINE_RE = re.compile(r"^- `([^`]+)`(\s*\(local\))?")
# MVP agents (orchestrator, coder, researcher) plus the build's reviewer.
CARD_NAMES = ["orchestrator", "coder", "researcher", "reviewer"]
CARD_MAX_CHARS = 2000  # the plan says about 300 tokens; this leaves headroom


@pytest.mark.parametrize("name", CARD_NAMES)
def test_role_card_exists_and_is_short(name):
    card = CARDS / f"{name}.md"
    assert card.is_file(), f"missing role card {card.relative_to(ROOT)}"
    text = card.read_text(encoding="utf-8")
    assert "**Job:**" in text and "**Never:**" in text, f"{name}: needs a Job line and a Never line"
    assert len(text) <= CARD_MAX_CHARS, f"{name}: {len(text)} chars, limit {CARD_MAX_CHARS}"


def map_entries() -> list[tuple[str, bool]]:
    lines = (ROOT / "MAP.md").read_text(encoding="utf-8").splitlines()
    return [(m.group(1), bool(m.group(2))) for m in map(MAP_LINE_RE.match, lines) if m]


def test_every_map_path_exists():
    missing = [p for p, local in map_entries() if not local and not (ROOT / p).exists()]
    assert not missing, f"MAP.md names paths that don't exist: {missing}"


@pytest.mark.parametrize("path", ["docker-compose.yml", "docker/worker/", "docker/postgres/", "pyproject.toml"])
def test_map_lists_week_one_paths(path):
    assert path in [p for p, _ in map_entries()], f"add `{path}` to MAP.md"
