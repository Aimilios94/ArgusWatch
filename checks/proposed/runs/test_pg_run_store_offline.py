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
    with pytest.raises(ValueError, match="unknown fields"):
        asyncio.run(getattr(store, method)(*args))


@pytest.mark.parametrize("fields", [{"id": "other"}, {"statuss": "done"}])
def test_update_run_refuses_id_and_unknown_fields(fields):
    from backend.app.runs.pg_store import PgRunStore

    store = PgRunStore(UNREACHABLE)
    with pytest.raises(ValueError, match="unknown fields"):
        asyncio.run(store.update_run("x", **fields))


@pytest.fixture
def app(tmp_path):
    from backend.app.main import build_app
    from backend.app.runs.store import MemoryRunStore
    from backend.app.safety.auth import AuthConfig, AuthService, MemoryAuthStore

    service = AuthService(
        MemoryAuthStore(),
        AuthConfig(rp_id="arguswatch.test", rp_name="t", origin="https://arguswatch.test"),
        lambda: dt.datetime.now(dt.UTC),
    )
    (tmp_path / "projects").mkdir()
    return build_app(
        auth_service=service,
        run_store=MemoryRunStore(),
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
