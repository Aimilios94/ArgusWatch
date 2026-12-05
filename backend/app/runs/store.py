"""The rows behind run folders: `run`, `run_step`, `checkpoint`. In memory here; Postgres comes with the `api`."""

import copy
import datetime as dt
from typing import Any, Protocol


class RunStore(Protocol):
    async def add_run(self, row: dict) -> None: ...
    async def update_run(self, run_id: str, **fields: Any) -> None: ...
    async def add_step(self, row: dict) -> None: ...
    async def add_checkpoint(self, row: dict) -> None: ...


class MemoryRunStore:
    def __init__(self) -> None:
        self._t: dict[str, list[dict]] = {"run": [], "run_step": [], "checkpoint": []}

    def snapshot(self) -> dict:
        return copy.deepcopy(self._t)

    async def add_run(self, row: dict) -> None:
        self._t["run"].append(dict(row))

    async def update_run(self, run_id: str, **fields: Any) -> None:
        for row in self._t["run"]:
            if row["id"] == run_id:
                row.update(fields)

    async def add_step(self, row: dict) -> None:
        self._t["run_step"].append(dict(row))

    async def add_checkpoint(self, row: dict) -> None:
        self._t["checkpoint"].append(dict(row))


def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.UTC)
