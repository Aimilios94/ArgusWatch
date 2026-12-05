"""One folder per task run: `<YYYY-MM-DDTHHMM>_<slug>` under the runs root.

Layout (docs/PLAN.md "Run folder layout"): summary.md (4 lines + `## Usage`), run.yaml, steps.yaml, decisions.yaml,
cost.yaml, output/, plus state.json (each agent's findings, append-only per agent) and checkpoint.json (one entry
after each step: plan, build, test), so an interrupted run resumes from its last finished step.
"""

import datetime as dt
import json
import os
import re
import tempfile
from collections.abc import Callable
from pathlib import Path

import yaml

from .store import RunStore

STEPS = ("plan", "build", "test")
FINAL_STATUSES = ("done", "error", "interrupted")
ID_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{4}_[a-z0-9-]{1,40}(_\d+)?")
SLUG_MAX = 40

SUMMARY_TEMPLATE = """- Asked: {task}
- Done:
- Result:
- Open:

## Usage
- Orchestrator: {orchestrator}
- Elapsed:
- Tokens and euros per model:
- Fix rounds:
- Reviews:
"""


def clean_slug(slug: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", slug.lower()).strip("-")
    return cleaned[:SLUG_MAX].strip("-") or "run"


def _write_atomic(path: Path, text: str) -> None:
    """Write via a temp file in the same folder, synced to disk, then replace: a crash never leaves half a file."""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


class Run:
    def __init__(self, run_id: str, path: Path, store: RunStore, clock: Callable[[], dt.datetime]) -> None:
        self.id = run_id
        self.path = path
        self._store = store
        self._clock = clock

    def _read_json(self, name: str, default):
        file = self.path / name
        return json.loads(file.read_text(encoding="utf-8")) if file.exists() else default

    async def add_state(self, agent: str, finding: dict) -> None:
        """Adds `finding` under the agent's own key; nothing already there changes."""
        entry = json.loads(json.dumps(finding))  # refuses what JSON can't hold, before touching the file
        state = self._read_json("state.json", {})
        state.setdefault(agent, []).append(entry)
        _write_atomic(self.path / "state.json", json.dumps(state, indent=2) + "\n")

    async def add_step(self, step: str, agent: str, tool: str, result: str, cost: float) -> None:
        row = {
            "run": self.id,
            "step": step,
            "agent": agent,
            "tool": tool,
            "result": result,
            "cost": cost,
            "at": self._clock().isoformat(),
        }
        steps = yaml.safe_load((self.path / "steps.yaml").read_text(encoding="utf-8")) or []
        steps.append({k: v for k, v in row.items() if k != "run"})
        _write_atomic(self.path / "steps.yaml", yaml.safe_dump(steps, sort_keys=False))
        await self._store.add_step(row)

    async def checkpoint(self, step: str, data: dict) -> None:
        if step not in STEPS:
            raise ValueError(f"unknown step {step!r}; one of {', '.join(STEPS)}")
        entry = {"step": step, "data": json.loads(json.dumps(data)), "at": self._clock().isoformat()}
        saved = self._read_json("checkpoint.json", {"checkpoints": []})
        saved["checkpoints"].append(entry)
        _write_atomic(self.path / "checkpoint.json", json.dumps(saved, indent=2) + "\n")
        await self._store.add_checkpoint({"run": self.id, **entry})

    async def last_checkpoint(self) -> dict | None:
        checkpoints = self._read_json("checkpoint.json", {"checkpoints": []})["checkpoints"]
        return checkpoints[-1] if checkpoints else None

    async def finish(self, status: str) -> None:
        if status not in FINAL_STATUSES:
            raise ValueError(f"unknown status {status!r}; one of {', '.join(FINAL_STATUSES)}")
        await self._store.update_run(self.id, status=status, ended=self._clock())


class RunFolders:
    def __init__(self, root: Path, store: RunStore, clock: Callable[[], dt.datetime]) -> None:
        self.root = Path(root)
        self._store = store
        self._clock = clock

    async def create(self, task: str, slug: str, orchestrator: str) -> Run:
        now = self._clock()
        base = f"{now:%Y-%m-%dT%H%M}_{clean_slug(slug)}"
        self.root.mkdir(parents=True, exist_ok=True)
        run_id, n = base, 1
        while True:
            path = self.root / run_id
            try:
                path.mkdir()
                break
            except FileExistsError:
                n += 1
                run_id = f"{base}_{n}"
        (path / "output").mkdir()
        (path / "summary.md").write_text(SUMMARY_TEMPLATE.format(task=task, orchestrator=orchestrator), "utf-8")
        meta = {"id": run_id, "task": task, "orchestrator": orchestrator, "started": now.isoformat()}
        (path / "run.yaml").write_text(yaml.safe_dump(meta, sort_keys=False), "utf-8")
        for name in ("steps.yaml", "decisions.yaml", "cost.yaml"):
            (path / name).write_text("[]\n", "utf-8")
        (path / "state.json").write_text("{}\n", "utf-8")
        await self._store.add_run(
            {
                "id": run_id,
                "task": task,
                "orchestrator": orchestrator,
                "status": "running",
                "started": now,
                "ended": None,
            }
        )
        return Run(run_id, path, self._store, self._clock)

    async def open(self, run_id: str) -> Run:
        if not ID_RE.fullmatch(run_id):
            raise ValueError(f"not a run id: {run_id!r}")
        path = self.root / run_id
        if not (path / "run.yaml").is_file():
            raise ValueError(f"no such run: {run_id}")
        return Run(run_id, path, self._store, self._clock)
