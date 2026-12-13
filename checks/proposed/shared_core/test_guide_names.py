from pathlib import Path

import pytest

DOCS = Path(__file__).resolve().parents[3] / "docs"


def reserved_guide_names(docs):
    return sorted(
        path.relative_to(docs).as_posix()
        for path in docs.rglob("*")
        if path.name.casefold() in {"claude.md", "agents.md"} and path.is_file()
    )


def test_docs_have_no_auto_loaded_guide_names():
    assert reserved_guide_names(DOCS) == []


@pytest.mark.parametrize("name", ["ClAuDe.Md", "aGeNtS.mD"])
def test_reserved_guide_names_ignore_case(tmp_path, name):
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / name).touch()
    assert reserved_guide_names(tmp_path) == [f"nested/{name}"]
