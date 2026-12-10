"""The `api` service (MVP item 7): login routes, the MCP server and a health check in one ASGI app.

Run inside the `api` container as `uvicorn --factory backend.app.main:app_from_env`. No host port: only the
compose network reaches it. The code is baked into the image, so no agent on `/projects` can change it.
"""

import os
import time
from pathlib import Path

from fastapi import FastAPI

from backend.app.api.auth import build_router
from backend.app.mcp.server import create_app as create_mcp_app
from backend.app.runs.folders import RunFolders
from backend.app.runs.store import RunStore, now_utc
from backend.app.safety.auth import AuthService

PROJECTS_ROOT = Path("/projects")
RUNS_ROOT = PROJECTS_ROOT / "ArgusWatch" / "runs"


def build_app(
    *,
    auth_service: AuthService,
    run_store: RunStore,
    projects_root: Path,
    runs_root: Path,
    token_secret: bytes,
) -> FastAPI:
    mcp_app = create_mcp_app(
        projects_root=projects_root,
        token_secret=token_secret,
        run_store=run_store,
        clock=lambda: int(time.time()),
        run_folders=RunFolders(runs_root, run_store, now_utc),
    )
    # FastMCP's session manager starts in its lifespan, so the outer app must run it.
    # No OpenAPI or docs pages: nothing outside the routes below is served.
    app = FastAPI(lifespan=mcp_app.lifespan, openapi_url=None, docs_url=None, redoc_url=None)

    @app.get("/health")
    async def health() -> dict:
        return {"ok": True}

    app.include_router(build_router(auth_service))
    # Mounted last: the MCP app serves `/mcp` itself; routes above match first.
    app.mount("/", mcp_app)
    return app


def app_from_env() -> FastAPI:
    # The api always has its database (compose): runs go to Postgres. MemoryRunStore is for tests only.
    from backend.app.db.settings import database_url_from_env
    from backend.app.runs.pg_store import PgRunStore
    from backend.app.safety.auth.factory import service_from_env

    return build_app(
        auth_service=service_from_env(),
        run_store=PgRunStore(database_url_from_env()),
        projects_root=PROJECTS_ROOT,
        runs_root=RUNS_ROOT,
        token_secret=os.environ["MCP_TOKEN_SECRET"].encode(),
    )
