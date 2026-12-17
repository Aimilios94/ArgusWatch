"""Validate the repository roadmap with the dashboard parser."""

from pathlib import Path

from scripts.session_tasks import saved_json
from scripts.vault_sync import roadmap_nodes


def test_repository_roadmap_format():
    root = Path(__file__).resolve().parents[3]
    data = saved_json(root, root / "docs/roadmap.json")
    assert roadmap_nodes(data) == {node["id"]: node for node in data}
