"""PR (d) d1-d2, MVP item 7: the run store's schema and field checks, and the `api` app, with no Docker.

Contract:
- `backend.app.db.tables.run` has nullable `role` (text) and `deadline` (timestamptz); migration 0002 (revises 0001)
  is the head.
- `PgRunStore(url)` refuses a row or update with a field its table doesn't have (`ValueError`) before it connects;
  `update_run` can't change `id`.
- `backend.app.main.build_app(auth_service=, run_store=, projects_root=, runs_root=, token_secret=)` serves
  `GET /health` -> 200 `{"ok": true}`, no OpenAPI or docs pages, `/auth/...` and MCP at `/mcp` (401 without a token).
- `backend.app.main.app_from_env()` gives the app a `PgRunStore`.
"""

import asyncio
import datetime as dt
from pathlib import Path

import pytest
import sqlalchemy as sa

# Never connected to: every refusal below happens before the first query.
UNREACHABLE = "postgresql+asyncpg://nobody:nothing@127.0.0.1:9/never_test"
ROOT = Path(__file__).resolve().parents[3]
SECRET = b"s" * 32


def test_run_table_has_nullable_role_and_deadline():
    from backend.app.db.tables import run

    assert isinstance(run.c.role.type, sa.Text) and run.c.role.nullable
    assert isinstance(run.c.deadline.type, sa.DateTime) and run.c.deadline.type.timezone and run.c.deadline.nullable


def test_migration_0002_adds_and_drops_exactly_the_two_nullable_columns(monkeypatch):
    import importlib.util

    path = ROOT / "backend/app/db/migrations/versions/0002_run_access.py"
    spec = importlib.util.spec_from_file_location("m0002", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    calls = []

    class Op:
        def add_column(self, table, column):
            timezone = getattr(column.type, "timezone", None)
            calls.append(("add", table, column.name, type(column.type).__name__, column.nullable, timezone))

        def drop_column(self, table, name):
            calls.append(("drop", table, name))

    monkeypatch.setattr(module, "op", Op())
    module.upgrade()
    assert calls == [("add", "run", "role", "Text", True, None), ("add", "run", "deadline", "DateTime", True, True)]
    calls.clear()
    module.downgrade()
    assert sorted(calls) == [("drop", "run", "deadline"), ("drop", "run", "role")]


def test_migration_0002_is_the_head_and_revises_0001():
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg = Config()
    cfg.set_main_option("script_location", (ROOT / "backend/app/db/migrations").as_posix())
    scripts = ScriptDirectory.from_config(cfg)
    assert scripts.get_heads() == ["0002"]
    assert scripts.get_revision("0002").down_revision == "0001"


@pytest.mark.parametrize(
    ("method", "args"),
    [
        (
            "add_run",
            ({"id": "x", "task": "t", "orchestrator": "o", "status": "running", "started": None, "rol": "coder"},),
        ),
        (
            "add_step",
            ({"run": "x", "step": "plan", "agent": "a", "tool": "t", "result": "ok", "cost": 0, "at": None, "id": 1},),
        ),
        ("add_checkpoint", ({"run": "x", "step": "plan", "data": {}, "at": None, "note": "n"},)),
    ],
)
def test_unknown_fields_are_refused_before_writing(method, args):
    from backend.app.runs.pg_store import PgRunStore

    store = PgRunStore(UNREACHABLE)
    wrong = {"add_run": "rol", "add_step": "id", "add_checkpoint": "note"}[method]
    with pytest.raises(ValueError, match="unknown fields") as refused:
        asyncio.run(getattr(store, method)(*args))
    assert str(refused.value).endswith(f"unknown fields {[wrong]}"), "only the wrong field is named"


@pytest.mark.parametrize("fields", [{"id": "other"}, {"statuss": "done"}])
def test_update_run_refuses_id_and_unknown_fields(fields):
    from backend.app.runs.pg_store import PgRunStore

    store = PgRunStore(UNREACHABLE)
    with pytest.raises(ValueError, match="unknown fields") as refused:
        asyncio.run(store.update_run("x", **fields))
    assert str(refused.value).endswith(f"unknown fields {list(fields)}")


@pytest.fixture
def memory_runs():
    from backend.app.runs.store import MemoryRunStore

    return MemoryRunStore()


@pytest.fixture
def app(tmp_path, memory_runs):
    from backend.app.main import build_app
    from backend.app.safety.auth import AuthConfig, AuthService, MemoryAuthStore

    service = AuthService(
        MemoryAuthStore(),
        AuthConfig(rp_id="arguswatch.test", rp_name="t", origin="https://arguswatch.test"),
        lambda: dt.datetime.now(dt.UTC),
    )
    (tmp_path / "projects").mkdir()
    return build_app(
        auth_service=service,
        run_store=memory_runs,
        projects_root=tmp_path / "projects",
        runs_root=tmp_path / "runs",
        token_secret=SECRET,
    )


def test_app_routes(app):
    from fastapi.testclient import TestClient

    mcp_headers = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}
    with TestClient(app) as client:
        health = client.get("/health")
        assert health.status_code == 200 and health.json() == {"ok": True}
        for path in ("/docs", "/redoc", "/openapi.json"):
            assert client.get(path).status_code == 404, path
        assert client.post("/auth/login/options").status_code == 200
        assert client.post("/mcp", json={}, headers=mcp_headers).status_code == 401


def test_mcp_answers_a_valid_run_token(app, memory_runs, tmp_path):
    """With a signed token for an active run, `/mcp` answers `initialize` (needs the MCP app's lifespan)."""
    import time

    from fastapi.testclient import TestClient
    from joserfc import jwt
    from joserfc.jwk import OctKey

    from backend.app.runs.folders import RunFolders

    now = int(time.time())

    async def new_run() -> str:
        # The run folder lives under the app's runs root (the `app` fixture's tmp_path / "runs").
        run = await RunFolders(tmp_path / "runs", memory_runs, lambda: dt.datetime.now(dt.UTC)).create("t", "mcp", "o")
        deadline = dt.datetime.fromtimestamp(now + 300, dt.UTC)
        await memory_runs.update_run(run.id, role="coder", deadline=deadline)
        return run.id

    run_id = asyncio.run(new_run())
    token = jwt.encode(
        {"alg": "HS256"}, {"role": "coder", "run_id": run_id, "exp": now + 200}, OctKey.import_key(SECRET)
    )
    headers = {
        "Accept": "application/json, text/event-stream",
        "Content-Type": "application/json",
        "Authorization": f"Bearer {token}",
    }
    params = {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "checks", "version": "1"}}
    with TestClient(app) as client:
        reply = client.post(
            "/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": params}
        )
    assert reply.status_code == 200
    assert reply.json()["result"]["serverInfo"]["name"] == "ArgusWatch"


def test_app_from_env_uses_the_postgres_run_store(monkeypatch, tmp_path):
    from backend.app import main
    from backend.app.runs.pg_store import PgRunStore

    for name, value in {
        "POSTGRES_USER": "nobody",
        "POSTGRES_PASSWORD": "nothing",
        "POSTGRES_DB": "never_test",
        "POSTGRES_HOST": "127.0.0.1",
        "POSTGRES_PORT": "9",
        "MCP_TOKEN_SECRET": SECRET.decode(),
        "WEBAUTHN_RP_ID": "arguswatch.test",
        "WEBAUTHN_ORIGIN": "https://arguswatch.test",
    }.items():
        monkeypatch.setenv(name, value)
    seen = {}
    monkeypatch.setattr(main, "build_app", lambda **kwargs: seen.update(kwargs) or "app")
    assert main.app_from_env() == "app"
    assert isinstance(seen["run_store"], PgRunStore)
    assert seen["token_secret"] == SECRET
    assert seen["projects_root"] == Path("/projects")
    assert seen["runs_root"] == Path("/projects/ArgusWatch/runs")
