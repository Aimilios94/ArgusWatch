"""Week 2, MVP item 5: run folders with stable ids, summary template, state.json, checkpoints (docs/PLAN.md
"Run folder layout", docs/plans/week2-fences.md).

Contract (backend/app/runs/), async like the rest of the backend:
- `RunFolders(root, store, clock)`; `await create(task, slug, orchestrator) -> Run`; `await open(run_id) -> Run`.
- `Run.id`, `Run.path`; `await add_state(agent, finding)`, `await add_step(step, agent, tool, result, cost)`,
  `await checkpoint(step, data)`, `await last_checkpoint()`, `await finish(status)`.
- `MemoryRunStore()` with `snapshot()` -> {"run": [...], "run_step": [...], "checkpoint": [...]} (rows as dicts).
Plain pytest: a temp folder, the in-memory store, a fixed clock.
"""

import asyncio
import datetime as dt
import json
import re

import pytest
import yaml

from backend.app.runs import MemoryRunStore, RunFolders

NOW = dt.datetime(2026, 1, 15, 15, 30, tzinfo=dt.UTC)
ID_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{4}_[a-z0-9-]{1,40}(_\d+)?")


def run(coro):
    return asyncio.run(coro)


@pytest.fixture
def store():
    return MemoryRunStore()


@pytest.fixture
def folders(tmp_path, store):
    return RunFolders(tmp_path / "runs", store, lambda: NOW)


def test_id_is_minute_and_slug(folders):
    r = run(folders.create("Fix the login test", "fix-login", "claude"))
    assert r.id == "2026-01-15T1530_fix-login"
    assert ID_RE.fullmatch(r.id)


def test_same_minute_same_slug_gets_a_suffix(folders):
    ids = [run(folders.create("t", "same", "claude")).id for _ in range(3)]
    assert ids == ["2026-01-15T1530_same", "2026-01-15T1530_same_2", "2026-01-15T1530_same_3"]


@pytest.mark.parametrize(
    ("slug", "expected"),
    [
        ("Fix Login: TradeHub!", "fix-login-tradehub"),
        ("!!!", "run"),
        ("../../etc/passwd", "etc-passwd"),
        ("a" * 60, "a" * 40),
    ],
)
def test_slug_is_cleaned_and_stays_inside_root(folders, tmp_path, slug, expected):
    r = run(folders.create("t", slug, "claude"))
    assert r.id == f"2026-01-15T1530_{expected}"
    assert r.path.resolve().parent == (tmp_path / "runs").resolve()


def test_folder_layout(folders):
    r = run(folders.create("t", "layout", "claude"))
    for name in ["summary.md", "run.yaml", "steps.yaml", "decisions.yaml", "cost.yaml", "state.json"]:
        assert (r.path / name).is_file(), name
    assert (r.path / "output").is_dir()


def test_summary_template_is_four_lines_and_a_usage_block(folders):
    r = run(folders.create("Fix the login test", "summary", "vibe"))
    lines = (r.path / "summary.md").read_text(encoding="utf-8").splitlines()
    assert lines[0] == "- Asked: Fix the login test"
    assert [line.split(":")[0] for line in lines[1:4]] == ["- Done", "- Result", "- Open"]
    usage = lines[lines.index("## Usage") + 1 :]
    assert "- Orchestrator: vibe" in usage
    for label in ["- Elapsed:", "- Tokens and euros per model:", "- Fix rounds:", "- Reviews:"]:
        assert any(line.startswith(label) for line in usage), label


def test_run_yaml_and_the_run_row(folders, store):
    r = run(folders.create("Fix the login test", "row", "claude"))
    meta = yaml.safe_load((r.path / "run.yaml").read_text(encoding="utf-8"))
    assert meta["id"] == r.id and meta["task"] == "Fix the login test" and meta["orchestrator"] == "claude"
    assert dt.datetime.fromisoformat(str(meta["started"])) == NOW
    row = store.snapshot()["run"][-1]
    assert (row["id"], row["orchestrator"], row["status"]) == (r.id, "claude", "running")


def test_state_json_is_append_only_per_agent(folders):
    r = run(folders.create("t", "state", "claude"))
    run(r.add_state("coder", {"found": "a"}))
    run(r.add_state("reviewer", {"found": "b"}))
    run(r.add_state("coder", {"found": "c"}))
    state = json.loads((r.path / "state.json").read_text(encoding="utf-8"))
    assert state == {"coder": [{"found": "a"}, {"found": "c"}], "reviewer": [{"found": "b"}]}


def test_state_json_refuses_what_it_cannot_store_and_stays_intact(folders):
    r = run(folders.create("t", "bad-state", "claude"))
    run(r.add_state("coder", {"found": "a"}))
    before = (r.path / "state.json").read_text(encoding="utf-8")
    with pytest.raises((TypeError, ValueError)):
        run(r.add_state("coder", {"found": object()}))
    assert (r.path / "state.json").read_text(encoding="utf-8") == before
    assert sorted(p.name for p in r.path.iterdir()) == sorted(
        ["summary.md", "run.yaml", "steps.yaml", "decisions.yaml", "cost.yaml", "state.json", "output"]
    )


def test_checkpoint_after_each_step(folders, store):
    r = run(folders.create("t", "cp", "claude"))
    assert run(r.last_checkpoint()) is None
    for step in ["plan", "build", "test"]:
        run(r.checkpoint(step, {"step": step}))
    saved = json.loads((r.path / "checkpoint.json").read_text(encoding="utf-8"))
    assert [c["step"] for c in saved["checkpoints"]] == ["plan", "build", "test"]
    assert run(r.last_checkpoint())["step"] == "test"
    assert [c["step"] for c in store.snapshot()["checkpoint"] if c["run"] == r.id] == ["plan", "build", "test"]


def test_checkpoint_refuses_an_unknown_step(folders):
    r = run(folders.create("t", "cp-bad", "claude"))
    with pytest.raises(ValueError):
        run(r.checkpoint("deploy", {}))


def test_reopened_run_resumes_from_its_last_checkpoint(folders):
    r = run(folders.create("t", "resume", "claude"))
    run(r.checkpoint("plan", {"plan": "x"}))
    again = run(folders.open(r.id))
    assert run(again.last_checkpoint())["data"] == {"plan": "x"}
    run(again.add_state("coder", {"found": "a"}))
    assert json.loads((r.path / "state.json").read_text(encoding="utf-8")) == {"coder": [{"found": "a"}]}


@pytest.mark.parametrize("bad", ["../x", "../2026-01-15T1530_x", "..", "2026-01-15T1530_none", "a/b"])
def test_open_refuses_unknown_or_escaping_ids(folders, tmp_path, bad):
    run(folders.create("t", "inside", "claude"))
    for outside in (tmp_path / "x", tmp_path / "2026-01-15T1530_x"):  # real run folders, but outside the root
        outside.mkdir()
        (outside / "run.yaml").write_text("id: x\n", encoding="utf-8")
    with pytest.raises(ValueError):
        run(folders.open(bad))


def test_steps_go_to_steps_yaml_and_run_step(folders, store):
    r = run(folders.create("t", "steps", "claude"))
    run(r.add_step("build", "coder", "write_file", "ok", 0.0))
    steps = yaml.safe_load((r.path / "steps.yaml").read_text(encoding="utf-8"))
    assert steps[-1]["agent"] == "coder" and steps[-1]["tool"] == "write_file"
    assert store.snapshot()["run_step"][-1]["run"] == r.id


def test_finish_sets_status_and_end_time(folders, store):
    r = run(folders.create("t", "finish", "claude"))
    run(r.finish("done"))
    row = [x for x in store.snapshot()["run"] if x["id"] == r.id][-1]
    assert row["status"] == "done" and row["ended"] is not None
    with pytest.raises(ValueError):
        run(r.finish("whatever"))
