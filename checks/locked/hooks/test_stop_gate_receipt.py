"""Exercise the installed Stop hook by path, using the locked suite's subprocess driver."""

import json

import pytest

from checks.locked.hooks.test_stop_gate import blocked, git, stop


@pytest.fixture
def checkout(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.invalid")
    git(tmp_path, "config", "user.name", "Test")
    (tmp_path / ".gitignore").write_bytes(b"runs/\n")
    (tmp_path / "tracked").write_bytes(b"original\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "base")
    return tmp_path


def receipt(root, head, contents):
    directory = root / "runs/host" / head
    directory.mkdir(parents=True)
    (directory / "full_gate.json").write_bytes(contents)


@pytest.mark.parametrize(
    "extra", [{}, {"accepted": ["src.py:4"]}, {"docs_only": True}], ids=["plain", "accept", "docs"]
)
def test_stop_allows_current_full_gate(checkout, extra):
    head = git(checkout, "rev-parse", "HEAD")
    receipt(checkout, head, json.dumps({"commit": head, "line": "GATE PASS win=1/0/0", **extra}).encode())
    assert stop(checkout) is None


@pytest.mark.parametrize("name", ["tracked", "new-file"])
def test_host_receipt_requires_clean_tree(checkout, name):
    head = git(checkout, "rev-parse", "HEAD")
    receipt(checkout, head, json.dumps({"commit": head, "line": "GATE PASS"}).encode())
    (checkout / name).write_bytes(b"pending\n")
    reply = stop(checkout)
    assert blocked(reply) and name in reply["reason"]


@pytest.mark.parametrize(
    "kind", ["wrong-folder", "wrong-commit", "partial", "embedded-pass", "non-string", "bad-json", "array"]
)
def test_invalid_host_receipt_falls_back_to_raw_gate(checkout, kind):
    head = git(checkout, "rev-parse", "HEAD")
    other = "0" * len(head)
    lines = {"partial": "GATE PARTIAL", "embedded-pass": "previous GATE PASS", "non-string": 1}
    data = {"commit": other if kind == "wrong-commit" else head, "line": lines.get(kind, "GATE PASS")}
    contents = {"bad-json": b"{", "array": b"[]"}.get(kind, json.dumps(data).encode())
    receipt(checkout, other if kind == "wrong-folder" else head, contents)
    assert blocked(stop(checkout))
    directory = checkout / "runs/gate"
    directory.mkdir(exist_ok=True)
    state = {"result": "PASS", "head": head, "dirty": False, "checkout": checkout.as_posix()}
    (directory / "last.json").write_bytes(json.dumps(state).encode())
    assert stop(checkout) is None
