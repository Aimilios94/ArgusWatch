"""Create the role-filtered MCP server and its stateless HTTP application."""

import ssl
from collections.abc import Awaitable, Callable
from pathlib import Path

import httpcore
import yaml
from fastmcp import FastMCP
from fastmcp.exceptions import AuthorizationError
from fastmcp.resources.types import TextResource
from fastmcp.server.middleware import Middleware
from fastmcp.tools.base import ToolResult
from mcp_types import SERVER_INFO_META_KEY

from backend.app.runs.folders import RunFolders
from backend.app.runs.store import RunAccessStore

from .auth import ROLES, RunVerifier
from .fetch import Fetch
from .file_tools import FileTools
from .git_tools import GitTools, RepositoryTooLarge
from .results import Results, ResultTooLarge, calling_run
from .run_tools import RunAuditMiddleware, RunTools

_CHECKOUT = Path(__file__).resolve().parents[3]
_TOOLS = frozenset(
    [
        "list_dir",
        "read_file",
        "write_file",
        "search_files",
        "read_more",
        "save_note",
        "log_action",
        "ask_human",
        "fetch_url",
        "git_status",
        "git_diff",
        "git_log",
        "git_branch",
        "git_commit",
    ]
)


def _card_tools(text: str) -> frozenset[str]:
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise ValueError("Missing role card front matter.")
    header = yaml.safe_load("\n".join(lines[1 : lines.index("---", 1)]))
    names = header.get("tools") if isinstance(header, dict) else None
    if not isinstance(names, list) or not all(isinstance(n, str) and n in _TOOLS for n in names):
        raise ValueError("Invalid role card tool list.")
    if len(set(names)) != len(names):
        raise ValueError("Duplicate tool on role card.")
    return frozenset(names)


def _card_uri(role: str) -> str:
    return f"arguswatch://docs/cards/{role}.md"


async def _preserve_tool_envelope(context, call_next):
    result = await call_next(context)
    if context.method == "tools/call" and (meta := result.get("_meta")):
        # The SDK stamps modern replies after the FastMCP result-size check.
        meta.pop(SERVER_INFO_META_KEY, None)
        if not meta:
            del result["_meta"]
    return result


class RoleMiddleware(Middleware):
    def __init__(self, verifier, tools, resources, results):
        self.verifier = verifier
        self.tools = tools
        self.resources = resources
        self.results = results

    async def on_list_tools(self, context, call_next):
        run = await self.verifier.current_run()
        if run is None:
            return []
        return [tool for tool in await call_next(context) if tool.name in self.tools[run.role]]

    async def on_call_tool(self, context, call_next):
        run = await self.verifier.current_run()
        if run is None or context.message.name not in self.tools[run.role]:
            return ToolResult(content="Tool access denied.", is_error=True)
        binding = calling_run.set(run)
        try:
            try:
                result = await call_next(context)
            except (ResultTooLarge, RepositoryTooLarge) as exc:
                result = exc.reply()
            except Exception:  # noqa: BLE001 - tool failures must not reveal arguments
                # Validation errors can include the caller's entire argument or a path.
                result = ToolResult(content="Tool call refused.", is_error=True)
            return self.results.checked(result)
        finally:
            calling_run.reset(binding)

    def _resources(self, run):
        if run is None:
            return ()
        if run.role == "researcher":
            return (_card_uri(run.role),)
        return self.resources

    async def on_list_resources(self, context, call_next):
        allowed = self._resources(await self.verifier.current_run())
        return [resource for resource in await call_next(context) if str(resource.uri) in allowed]

    async def check_resource_access(self, context):
        if str(context.message.uri) not in self._resources(await self.verifier.current_run()):
            raise AuthorizationError("Resource access denied.")

    async def on_discover(self, context, call_next):
        if await self.verifier.current_run() is None:
            raise AuthorizationError("Run access denied.")
        # FastMCP discovery contains capabilities and versions. Catalogs go through list hooks.
        return await call_next(context)


def create_app(
    *,
    projects_root: Path,
    token_secret: bytes,
    run_store: RunAccessStore,
    clock: Callable[[], int],
    include_c2: bool = True,
    run_folders: RunFolders | None = None,
    fetch_resolver: Callable[[str], Awaitable[list[str]]] | None = None,
    fetch_network_backend: httpcore.AsyncNetworkBackend | None = None,
    fetch_clock: Callable[[], float] | None = None,
    fetch_ssl_context: ssl.SSLContext | None = None,
    cards_root: Path | None = None,
    deliver_question: Callable[..., Awaitable[None]] | None = None,
):
    if run_folders is None:
        raise ValueError("Run storage is required.")

    verifier = RunVerifier(token_secret, run_store, clock)
    results = Results(clock)
    runs = RunTools(run_folders, clock)
    files = FileTools(projects_root.resolve(strict=True), results)
    cards = cards_root or _CHECKOUT / "backend/app/agents/cards"
    documents = {f"arguswatch://docs/{name}": (_CHECKOUT / name).read_text("utf-8") for name in ("MAP.md", "AGENTS.md")}
    tools = {}
    for role in ROLES:
        card = (cards / f"{role}.md").read_text("utf-8")
        tools[role] = _card_tools(card)
        documents[_card_uri(role)] = card

    middleware: list[Middleware] = [
        RunAuditMiddleware(runs, _TOOLS),
        RoleMiddleware(verifier, tools, documents.keys(), results),
    ]
    server = FastMCP(
        "ArgusWatch",
        auth=verifier,
        middleware=middleware,
        tasks=False,
        mask_error_details=True,
    )
    server._mcp_server.middleware.append(_preserve_tool_envelope)
    for handler in (files.list_dir, files.read_file, files.write_file, files.search_files, results.read_more):
        server.tool(handler, output_schema=None)
    if include_c2:
        git = GitTools(files.root, results)
        fetch = Fetch(results, fetch_resolver, fetch_network_backend, fetch_clock, fetch_ssl_context)
        for handler in (git.git_status, git.git_diff, git.git_log, git.git_branch, git.git_commit, fetch.fetch_url):
            server.tool(handler, output_schema=None)
        for handler in (runs.save_note, runs.log_action, runs.ask_human):
            server.tool(handler, output_schema=None)
    for uri, document in documents.items():
        server.add_resource(
            TextResource(uri=uri, name=uri.rsplit("/", 1)[-1], text=document, mime_type="text/markdown")
        )
    return server.http_app(path="/mcp", transport="streamable-http", stateless_http=True, json_response=True)
