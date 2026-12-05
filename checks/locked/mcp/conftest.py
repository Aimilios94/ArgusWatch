"""Contract:
backend.app.mcp.server.create_app(*, projects_root: Path, token_secret: bytes,
    run_store: RunAccessStore, clock: Callable[[], int], include_c2: bool = True,
    run_folders: RunFolders | None = None, fetch_resolver: Callable[[str], Awaitable[list[str]]] | None = None,
    fetch_network_backend: httpcore.AsyncNetworkBackend | None = None,
    fetch_clock: Callable[[], float] | None = None,
    fetch_ssl_context: ssl.SSLContext | None = None,
    cards_root: Path | None = None,
    deliver_question: Callable[..., Awaitable[None]] | None = None)
    -> lifespan-capable ASGI app at /mcp.
backend.app.runs.store.MemoryRunStore() supplies async add_run(row), update_run(run_id,
    **fields), get_run_access(run_id), and synchronous snapshot(). RunAccess contains
    role, status, ended and deadline (UTC datetime). backend.app.runs.folders.RunFolders(root, store, clock)
    supplies async create(task, slug, orchestrator) -> Run with id, path and async finish(status).
fastmcp.Client(transport, timeout=5, mode="legacy" for in-memory calls), fastmcp.client.transports.StreamableHttpTransport(url,
    headers=..., httpx_client_factory=...), httpx2.AsyncClient(transport=..., **kwargs),
    httpx2.ASGITransport(app=...) and joserfc.jwt.encode(header, claims, OctKey.import_key(bytes)).
FastMCPTransport(app.state.fastmcp_server) uses the in-memory client with
    backend.app.mcp.auth.get_access_token() patched to return the verified
    fastmcp.server.auth.auth.AccessToken(token, client_id, scopes, expires_at, claims).
Tool calls return one JSON object in one text block, with no structured content or metadata.
"""

import asyncio
import builtins
import datetime as dt
import io
import json
import os
import socket
import time
from contextlib import asynccontextmanager, contextmanager
from contextvars import ContextVar
from unittest.mock import patch

import httpx2
import pytest
from joserfc import jwt
from joserfc.jwk import OctKey

from backend.app.runs.folders import RunFolders
from backend.app.runs.store import MemoryRunStore

# FastMCP otherwise consults a local dotenv file while initializing its settings.
with patch.dict(os.environ, {"FASTMCP_ENV_FILE": os.devnull, "FASTMCP_TELEMETRY_MODE": "off"}):
    from fastmcp import Client
    from fastmcp.client.transports import FastMCPTransport, StreamableHttpTransport
    from fastmcp.server.auth.auth import AccessToken

    from backend.app.mcp import auth
    from backend.app.mcp.server import create_app

IDENTITY = ContextVar("mcp_test_identity", default=None)

URL = "http://localhost/mcp"
SECRET = b"synthetic-test-signing-key-only-123"
ROLES = ("orchestrator", "coder", "reviewer", "researcher")
C1 = {"list_dir", "read_file", "write_file", "search_files", "read_more"}
TOOLS = {
    "orchestrator": {
        "list_dir",
        "read_file",
        "search_files",
        "read_more",
        "log_action",
        "ask_human",
        "git_status",
        "git_log",
    },
    "coder": C1
    | {"save_note", "log_action", "ask_human", "git_status", "git_diff", "git_log", "git_branch", "git_commit"},
    "reviewer": {
        "list_dir",
        "read_file",
        "search_files",
        "read_more",
        "log_action",
        "git_status",
        "git_diff",
        "git_log",
    },
    "researcher": {"fetch_url", "read_more", "save_note", "log_action"},
}


class MCP:
    def __init__(self, tmp_path):
        self.root = tmp_path / "projects"
        self.root.mkdir()
        self.now = int(time.time())
        self.store = MemoryRunStore()
        self.folders = RunFolders(tmp_path / "runs", self.store, self.datetime)

    def datetime(self):
        return dt.datetime.fromtimestamp(self.now, dt.UTC)

    async def new_run(self, role="coder"):
        run = await self.folders.create("MCP check", "mcp", "test")
        await self.store.update_run(run.id, role=role, deadline=self.datetime() + dt.timedelta(seconds=300))
        return run

    def claims(self, run, role="coder"):
        return {"role": role, "run_id": run.id, "exp": self.now + 300}

    def sign(self, claims, secret=SECRET):
        return jwt.encode({"alg": "HS256"}, claims, OctKey.import_key(secret))

    @asynccontextmanager
    async def server(self, *, include_c2=False, start_lifespan=False, token_secret=SECRET, **dependencies):
        app = create_app(
            projects_root=self.root,
            token_secret=token_secret,
            run_store=self.store,
            clock=lambda: self.now,
            include_c2=include_c2,
            run_folders=self.folders,
            **dependencies,
        )
        if start_lifespan:
            async with app.router.lifespan_context(app):
                yield app
        else:
            yield app

    @asynccontextmanager
    async def http_client(self, app, token):
        def factory(**kwargs):
            return httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app), **kwargs)

        transport = StreamableHttpTransport(
            URL, headers={"Authorization": f"Bearer {token}"}, httpx_client_factory=factory
        )
        async with Client(transport, timeout=5) as client:
            yield client

    @asynccontextmanager
    async def client(self, app, claims, *, timeout=5):
        identity = AccessToken(
            token=self.sign(claims),
            client_id="unknown",
            scopes=[],
            expires_at=claims["exp"],
            claims=claims,
        )
        token = IDENTITY.set(identity)
        try:
            with patch.object(auth, "get_access_token", IDENTITY.get):
                async with Client(FastMCPTransport(app.state.fastmcp_server), timeout=timeout, mode="legacy") as client:
                    await client.list_tools(cache_mode="bypass")
                    yield client
        finally:
            IDENTITY.reset(token)

    @asynccontextmanager
    async def active(self, role="coder", *, include_c2=False, http=False):
        run = await self.new_run(role)
        claims = self.claims(run, role)
        async with self.server(include_c2=include_c2, start_lifespan=http) as app:
            manager = self.http_client(app, self.sign(claims)) if http else self.client(app, claims)
            async with manager as client:
                yield client, run

    async def raw(self, app, token, method, params=None):
        headers = {"Accept": "application/json, text/event-stream"}
        if token is not None:
            headers["Authorization"] = f"Bearer {token}"
        if params is None:
            params = (
                {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "checks", "version": "1"}}
                if method == "initialize"
                else {}
            )
        async with httpx2.AsyncClient(transport=httpx2.ASGITransport(app=app)) as client:
            return await client.post(
                URL, headers=headers, json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
            )

    async def pages(self, client, pointer, *, forbidden=()):
        """Read a complete continuation with a bounded loop and check every wire envelope."""
        section = 0
        chunks = []
        for _ in range(2048):
            reply = await client.call_tool_mcp("read_more", {"result_id": pointer, "section": section})
            assert not reply.is_error
            wire = reply.model_dump_json(by_alias=True, exclude_none=True)
            assert len(wire) <= 4000 and all(value not in wire for value in forbidden)
            assert reply.structured_content is None and reply.meta is None
            (block,) = reply.content
            page = json.loads(block.text)
            chunks.append(page["quoted_data"])
            following = page.get("next_section")
            if following is None:
                return chunks
            assert following > section
            section = following
        pytest.fail("continuation did not terminate")

    async def call(self, client, name, /, **arguments):  # positional-only: a tool argument may be called `name`
        result = await client.call_tool_mcp(name, arguments)
        assert not result.is_error
        assert len(result.content) == 1
        assert result.structured_content is None
        assert result.meta is None
        return json.loads(result.content[0].text)


@pytest.fixture
def mcp(tmp_path):
    return MCP(tmp_path)


@pytest.fixture
def run():
    def execute(coroutine):
        # The Windows proactor constructs its wakeup socketpair during loop creation.
        with asyncio.Runner() as runner:
            loop = runner.get_loop()

            def unexpected(*args, **kwargs):
                pytest.fail("real DNS or TCP called")

            with (
                patch.object(loop, "sock_connect", unexpected),
                patch.object(socket, "getaddrinfo", unexpected),
                patch.object(socket.socket, "connect", unexpected),
                patch.object(socket.socket, "connect_ex", unexpected),
            ):
                return runner.run(coroutine)

    return execute


@pytest.fixture
def role_tools():
    return TOOLS


@pytest.fixture
def c1_tools():
    return C1


@pytest.fixture
def forbid_open(monkeypatch):
    @contextmanager
    def guard(target):
        def observe(opener):
            def checked(path, *args, **kwargs):
                if isinstance(path, (str, bytes, os.PathLike)) and os.path.abspath(os.fsdecode(path)) == str(target):
                    pytest.fail("opened a forbidden fixture file")
                return opener(path, *args, **kwargs)

            return checked

        with monkeypatch.context() as local:
            for module in (builtins, io, os):
                local.setattr(module, "open", observe(module.open))
            yield

    return guard
