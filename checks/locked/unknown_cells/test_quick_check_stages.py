import json
from datetime import UTC, datetime, timedelta

import pytest

from scripts import quick_check

START = datetime(2026, 12, 19, 5, 45, tzinfo=UTC)


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    git_outputs = {
        ("rev-parse", "--abbrev-ref", "HEAD"): b"feat/unknown-cells\n",
        ("rev-parse", "HEAD"): b"a" * 40 + b"\n",
    }
    monkeypatch.setattr(quick_check, "git", lambda root, *args: git_outputs[args])
    return tmp_path


@pytest.mark.parametrize("stage", ["build", "fix", "brief", "lock"])
def test_new_stage_starts_and_stops(checkout, stage, monkeypatch, capsys):
    monkeypatch.setattr(quick_check, "now", lambda: START)
    assert quick_check.main(["stage", "start", stage], root=checkout) == 0
    session = checkout / "runs/session"
    assert json.loads((session / "stage-open.json").read_bytes()) == {
        stage: {"date": "2026-12-19T05:45:00+00:00", "branch": "feat/unknown-cells", "head": "a" * 40}
    }

    monkeypatch.setattr(quick_check, "now", lambda: START + timedelta(seconds=5))
    assert quick_check.main(["stage", "stop", stage], root=checkout) == 0
    assert json.loads((session / "stage-open.json").read_bytes()) == {}
    assert json.loads((session / "stages.jsonl").read_bytes()) == {
        "date": "2026-12-19T05:45:05+00:00",
        "branch": "feat/unknown-cells",
        "head": "a" * 40,
        "stage": stage,
        "seconds": 5,
        "result": "completed",
    }
    assert capsys.readouterr().out == f"Started stage {stage}.\nStopped stage {stage}.\n"


def test_report_counts_new_stages_as_work(checkout, capsys):
    session = checkout / "runs/session"
    session.mkdir(parents=True)
    records = [
        {
            "date": "2026-12-19T05:45:00+00:00",
            "branch": "feat/unknown-cells",
            "head": "a" * 40,
            "stage": stage,
            "seconds": seconds,
            "result": "completed",
        }
        for stage, seconds in [("build", 4), ("fix", 8), ("brief", 16), ("lock", 32), ("waiting_owner", 20)]
    ]
    (session / "stages.jsonl").write_bytes("".join(json.dumps(record) + "\n" for record in records).encode())
    assert quick_check.main(["report"], root=checkout) == 0
    assert capsys.readouterr().out.splitlines() == [
        "feat/unknown-cells",
        "  brief: 16.000 s",
        "  build: 4.000 s",
        "  fix: 8.000 s",
        "  lock: 32.000 s",
        "  waiting_owner: 20.000 s",
        "  Waiting share: 25.0%",
        "Overall waiting share: 25.0%",
    ]
