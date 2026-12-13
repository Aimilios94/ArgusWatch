import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
DOCS = ROOT / "docs"


def reserved_guide_names(docs):
    return sorted(
        path.relative_to(docs).as_posix()
        for path in docs.rglob("*")
        if path.name.casefold() in {"claude.md", "agents.md"} and path.is_file()
    )


def test_docs_have_no_auto_loaded_guide_names():
    assert reserved_guide_names(DOCS) == []


def test_active_expertise_guide_references_exist():
    pattern = re.compile(r"docs/learning/expertise/[\w.-]+\.md\b")
    sources = [ROOT / "AGENTS.md"]
    for folder in (ROOT / "shared_core", DOCS / "generated"):
        sources.extend(path for path in folder.rglob("*") if path.is_file())

    referenced = set()
    missing = []
    for source in sorted(sources):
        for guide in set(pattern.findall(source.read_text(encoding="utf-8"))):
            referenced.add(guide)
            if not (ROOT / guide).is_file():
                missing.append((source.relative_to(ROOT).as_posix(), guide))

    assert missing == []
    assert referenced >= {
        "docs/learning/expertise/claude-builder.md",
        "docs/learning/expertise/codex.md",
        "docs/learning/expertise/reviewer.md",
    }


@pytest.mark.parametrize("name", ["ClAuDe.Md", "aGeNtS.mD"])
def test_reserved_guide_names_ignore_case(tmp_path, name):
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / name).touch()
    assert reserved_guide_names(tmp_path) == [f"nested/{name}"]
