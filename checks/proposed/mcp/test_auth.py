"""Contract:
Shared conftest MCP server and JWT claims (role, run_id, exp). FastMCP JWTVerifier
checks HS256 signatures. ArgusWatch requires exp, role and run_id.
backend.app.mcp.auth.mint_run_token(*, role, run_id, expires_at, secret) issues JWTs.
backend.app.mcp.limits.MIN_TOKEN_SECRET_BYTES = 32. create_app(cards_root=...) reads trusted
Markdown role cards with a YAML tools list at the top. fastmcp.Client.list_tools(), call_tool(name, arguments),
list_resources(), read_resource(uri); fastmcp.exceptions.ToolError on tool refusal
and mcp.MCPError on resource refusal. Fixed URIs are
arguswatch://docs/MAP.md, arguswatch://docs/AGENTS.md and arguswatch://docs/cards/<role>.md.
MCP tools read_file(path: str), write_file(path: str, text: str).
For in-memory tests, app.state.fastmcp_server is passed to
fastmcp.client.transports.FastMCPTransport(server). The authorization middleware uses
backend.app.mcp.auth.get_access_token() returning fastmcp.server.auth.auth.AccessToken
(token, client_id, scopes, expires_at, claims). The file handler uses
backend.app.mcp.file_tools.open_fenced(root, raw, *, directory=False).
"""

import base64
import hashlib
import hmac
import json
import re
from pathlib import Path

import pytest
import yaml
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import JWTVerifier
from joserfc import jwt
from joserfc.jwk import OctKey
from mcp import MCPError

from backend.app.mcp import auth, file_tools, limits

ROLES = ("orchestrator", "coder", "reviewer", "researcher")
MAP = "arguswatch://docs/MAP.md"


CARDS = Path(__file__).resolve().parents[3] / "backend/app/agents/cards"


def card_tools_field(role):
    """Locate the trusted card's YAML tools field, preserving the surrounding Markdown."""
    source = (CARDS / f"{role}.md").read_text(encoding="utf-8")
    match = re.search(r"^tools:[^\n]*(?:\n[ \t]*-[ \t]+[^\n]+)*", source, re.MULTILINE)
    assert match, f"missing tools list on {role} card"
    return source, match


async def names(client):
    tools = await client.list_tools(cache_mode="bypass")
    assert all(tool.description and len(tool.description.splitlines()) == 1 for tool in tools)
    listed = {tool.name for tool in tools}
    assert len(listed) == len(tools)
    return listed


async def assert_unauthorized(mcp, app, token, valid):
    assert (await mcp.raw(app, valid, "initialize")).status_code == 200
    async with mcp.http_client(app, valid) as client:
        assert "read_file" in await names(client)
    for method in ("initialize", "tools/list"):
        denied = await mcp.raw(app, token, method)
        assert denied.status_code == 401
        contains_tools = '"tools"' in denied.text
        assert not contains_tools


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("include_c2", [False, True], ids=["c1", "c2"])
def test_role_lists_exact_tools(run, mcp, role_tools, c1_tools, role, include_c2):
    async def check():
        async with mcp.active(role, include_c2=include_c2, http=True) as (client, _):
            expected = role_tools[role] if include_c2 else role_tools[role] & c1_tools
            listed = await names(client)
            assert listed == expected
            _, field = card_tools_field(role)
            card_tools = set(yaml.safe_load(field.group())["tools"])
            assert listed == (card_tools if include_c2 else card_tools & c1_tools)

    run(check())


def test_hidden_tool_call_denied(run, mcp, monkeypatch):
    (mcp.root / "sample.txt").write_text("synthetic-content", encoding="utf-8")
    opened = []
    real_open = file_tools.open_fenced

    def observe(root, raw, *, directory=False):
        opened.append(raw)
        return real_open(root, raw, directory=directory)

    async def check():
        monkeypatch.setattr(file_tools, "open_fenced", observe)
        researcher = await mcp.new_run("researcher")
        claims = mcp.claims(researcher, "researcher")
        async with mcp.active() as (client, _):
            assert (await mcp.call(client, "read_file", path="sample.txt"))["result_id"]
            assert opened == ["sample.txt"]
        opened.clear()
        async with mcp.server() as app, mcp.client(app, claims) as client:
            assert "read_more" in await names(client)
            with pytest.raises((ToolError, MCPError)):
                await client.call_tool("read_file", {"path": "sample.txt"})
            assert not opened

    run(check())


def token_case(run, mcp, mutate):
    async def check():
        row = await mcp.new_run()
        claims = mcp.claims(row)
        valid = mcp.sign(claims)
        token = mutate(claims, valid)
        async with mcp.server(start_lifespan=True) as app:
            await assert_unauthorized(mcp, app, token, valid)

    run(check())


def test_missing_token(run, mcp):
    token_case(run, mcp, lambda claims, valid: None)


def test_bad_signature(run, mcp):
    def mutate(claims, valid):
        body, signature = valid.rsplit(".", 1)
        first = "A" if signature[0] != "A" else "B"
        return f"{body}.{first}{signature[1:]}"

    token_case(run, mcp, mutate)


def test_expired_token(run, mcp):
    # Keep exp in the real verifier's future so only the injected clock is at expiry.
    mcp.now += 60
    token_case(run, mcp, lambda claims, valid: mcp.sign(claims | {"exp": mcp.now}))


def test_unknown_role(run, mcp):
    token_case(run, mcp, lambda claims, valid: mcp.sign(claims | {"role": "invented"}))


@pytest.mark.parametrize("variant", ["other-secret", "none", "no-exp", "past-exp"])
def test_invalid_jwt(run, mcp, variant):
    def mutate(claims, valid):
        if variant == "other-secret":
            return mcp.sign(claims, b"independent-synthetic-key-only-123")
        if variant == "no-exp":
            return mcp.sign({key: value for key, value in claims.items() if key != "exp"})
        if variant == "past-exp":
            return mcp.sign(claims | {"exp": mcp.now - 60})

        def encode(data):
            return base64.urlsafe_b64encode(json.dumps(data).encode()).decode().rstrip("=")

        return f"{encode({'alg': 'none'})}.{encode(claims)}."

    token_case(run, mcp, mutate)


async def write_control(mcp, client):
    await mcp.call(client, "write_file", path="allowed.txt", text="allowed")
    assert (mcp.root / "allowed.txt").read_text(encoding="utf-8") == "allowed"


async def assert_write_denied(mcp, client):
    with pytest.raises(ToolError):
        await client.call_tool("write_file", {"path": "denied.txt", "text": "synthetic"})
    assert not (mcp.root / "denied.txt").exists()


def test_ended_run(run, mcp):
    async def check():
        async with mcp.active() as (client, row):
            assert "write_file" in await names(client)
            await write_control(mcp, client)
            await row.finish("done")
            assert await names(client) == set()
            await assert_write_denied(mcp, client)

    run(check())


def test_role_mismatch(run, mcp):
    async def check():
        row = await mcp.new_run("reviewer")
        async with mcp.server() as app:
            async with mcp.client(app, mcp.claims(row, "reviewer")) as client:
                assert "read_file" in await names(client)
            async with mcp.client(app, mcp.claims(row, "coder")) as client:
                assert await names(client) == set()
                await assert_write_denied(mcp, client)

    run(check())


def test_store_error_denies_call(run, mcp, monkeypatch):
    async def broken_lookup(run_id):
        raise RuntimeError("synthetic lookup failure")

    async def check():
        async with mcp.active() as (client, _):
            await write_control(mcp, client)
            monkeypatch.setattr(mcp.store, "get_run_access", broken_lookup)
            await assert_write_denied(mcp, client)

    run(check())


@pytest.mark.parametrize("role", ROLES)
def test_reads_fixed_resources(run, mcp, role):
    checkout = Path(__file__).resolve().parents[3]
    files = {f"arguswatch://docs/cards/{name}.md": f"backend/app/agents/cards/{name}.md" for name in ROLES}
    files.update({MAP: "MAP.md", "arguswatch://docs/AGENTS.md": "AGENTS.md"})
    allowed = {f"arguswatch://docs/cards/{role}.md"} if role == "researcher" else set(files)
    (mcp.root / "MAP.md").write_text("wrong checkout", encoding="utf-8")

    async def check():
        async with mcp.active(role) as (client, _):
            assert {str(resource.uri) for resource in await client.list_resources()} == allowed
            for uri, path in files.items():
                if uri not in allowed:
                    with pytest.raises(MCPError):
                        await client.read_resource(uri)
                else:
                    (content,) = await client.read_resource(uri)
                    matches = content.text == (checkout / path).read_text(encoding="utf-8")
                    assert matches

    run(check())


def test_ended_run_cannot_read_resource(run, mcp):
    async def check():
        async with mcp.active() as (client, row):
            assert await client.read_resource(MAP)
            await row.finish("done")
            with pytest.raises(MCPError):
                await client.read_resource(MAP)

    run(check())


def test_production_token_and_deadline(run, mcp, monkeypatch):
    verified = []
    real_verify = JWTVerifier.load_access_token

    async def observe(self, token):
        verified.append(token)
        return await real_verify(self, token)

    monkeypatch.setattr(JWTVerifier, "load_access_token", observe)
    secret = bytes(range(32))

    async def check():
        row = await mcp.new_run()
        claims = mcp.claims(row)
        token = auth.mint_run_token(role="coder", run_id=row.id, expires_at=claims["exp"], secret=secret)
        decoded = jwt.decode(token, OctKey.import_key(secret), algorithms=["HS256"])
        assert decoded.header["alg"] == "HS256"
        assert {k: decoded.claims[k] for k in claims} == claims
        late = mcp.sign(claims | {"exp": claims["exp"] + 1}, secret)
        async with mcp.server(start_lifespan=True, token_secret=secret) as app:
            await assert_unauthorized(mcp, app, late, token)
            assert token in verified

    run(check())


def test_minimum_token_secret(run, mcp):
    assert limits.MIN_TOKEN_SECRET_BYTES == 32

    async def check():
        async with mcp.server(start_lifespan=True, token_secret=bytes(range(32))) as app:
            row = await mcp.new_run()
            assert (await mcp.raw(app, mcp.sign(mcp.claims(row), bytes(range(32))), "initialize")).status_code == 200
        with pytest.raises(ValueError):
            async with mcp.server(start_lifespan=True, token_secret=bytes(range(31))):
                pytest.fail("accepted a short key")

    run(check())


@pytest.mark.parametrize(
    "change",
    [
        {"role": None},
        {"run_id": None},
        {"role": ["coder"]},
        {"run_id": 12},
        {"exp": "numeric-string"},
        {"exp": True},
    ],
)
def test_signed_claim_schema(run, mcp, change):
    def mutate(claims, valid):
        changed = claims | change
        if changed.get("exp") == "numeric-string":
            changed["exp"] = str(claims["exp"])
        return mcp.sign({k: v for k, v in changed.items() if v is not None})

    token_case(run, mcp, mutate)


def signed_header(secret, claims, header):
    def segment(obj):
        return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=")

    payload = b".".join([segment(header), segment(claims)])
    digest = hashlib.sha512 if header["alg"] == "HS512" else hashlib.sha256
    return (payload + b"." + base64.urlsafe_b64encode(hmac.digest(secret, payload, digest)).rstrip(b"=")).decode()


@pytest.mark.parametrize("variant", ["HS512", "critical", "untrusted-kid", "url-kid"])
def test_signed_jwt_headers(run, mcp, variant, tmp_path, forbid_open):
    key = bytes(range(64))
    alternate_key = bytes(reversed(key))
    fixture_key = tmp_path / "synthetic-key"
    fixture_key.write_bytes(alternate_key)
    header = {"alg": "HS256"}
    if variant == "HS512":
        header["alg"] = variant
    elif variant == "critical":
        header.update(crit=["fixture-feature"], **{"fixture-feature": True})
    else:
        header["kid"] = "https://keys.fixture.invalid/key" if variant == "url-kid" else str(fixture_key)

    async def check():
        claims = mcp.claims(await mcp.new_run())
        token = signed_header(alternate_key if variant.endswith("kid") else key, claims, header)
        async with mcp.server(start_lifespan=True, token_secret=key) as app:
            with forbid_open(fixture_key):
                await assert_unauthorized(mcp, app, token, mcp.sign(claims, key))

    run(check())


@pytest.mark.parametrize("transition", ["ended", "status", "missing"])
def test_active_run_rechecked_over_http(run, mcp, monkeypatch, transition):
    async def check():
        async with mcp.active(http=True) as (client, row):
            await write_control(mcp, client)
            assert await client.read_resource(MAP)
            if transition == "missing":

                async def missing(run_id):
                    assert run_id == row.id

                monkeypatch.setattr(mcp.store, "get_run_access", missing)
            elif transition == "status":
                await mcp.store.update_run(row.id, status="done")
            else:
                await mcp.store.update_run(row.id, ended=mcp.datetime())
            with pytest.raises((ToolError, MCPError)):
                await client.call_tool("write_file", {"path": "denied.txt", "text": "refused"})
            with pytest.raises(MCPError):
                await client.read_resource(MAP)
            assert not (mcp.root / "denied.txt").exists()

    run(check())


def test_interleaved_http_identities(run, mcp, role_tools):
    async def check():
        coder = await mcp.new_run()
        researcher = await mcp.new_run("researcher")
        coder_token = mcp.sign(mcp.claims(coder))
        research_token = mcp.sign(mcp.claims(researcher, "researcher"))
        foreign = {"run_id": coder.id, "role": "coder"}
        async with (
            mcp.server(include_c2=True, start_lifespan=True) as app,
            mcp.http_client(app, coder_token) as writer,
            mcp.http_client(app, research_token) as reader,
        ):
            for token in (coder_token, research_token, coder_token):
                response = await mcp.raw(app, token, "initialize")
                assert response.status_code == 200 and "result" in response.json()
                assert response.headers["content-type"].split(";")[0] == "application/json"
                assert "mcp-session-id" not in response.headers
            await write_control(mcp, writer)
            for args in ({}, foreign):
                with pytest.raises((MCPError, ToolError)):
                    await reader.call_tool("write_file", {"path": "denied.txt", "text": "hidden", **args}, meta=foreign)
            assert not (mcp.root / "denied.txt").exists()
            saved = await reader.call_tool_mcp("save_note", {"text": "researcher-owned"}, meta=foreign)
            assert not saved.is_error
            state = json.loads((researcher.path / "state.json").read_text(encoding="utf-8"))
            assert [r["text"] for r in state["researcher"]] == ["researcher-owned"]
            assert json.loads((coder.path / "state.json").read_text(encoding="utf-8")) == {}
            assert await writer.read_resource(MAP)
            with pytest.raises(MCPError):
                await reader.read_resource_mcp(MAP, meta=foreign)
            assert await reader.read_resource("arguswatch://docs/cards/researcher.md")
            discovery = await reader.session.send_discover("2026-07-28")
            assert "capabilities" in discovery and "supportedVersions" in discovery
            for hidden in role_tools["coder"] - role_tools["researcher"]:
                assert hidden not in json.dumps(discovery)
            assert await names(writer) == role_tools["coder"]
            assert await names(reader) == role_tools["researcher"]
            assert (await mcp.call(writer, "read_file", path="allowed.txt"))["result_id"]

    run(check())


@pytest.mark.parametrize("invalid", ["malformed", "unknown"])
def test_trusted_role_card_controls_dispatch(run, mcp, role_tools, tmp_path, invalid):
    cards = tmp_path / "trusted-cards"
    cards.mkdir()

    def write_card(role, tools):
        original, field = card_tools_field(role)
        value = yaml.safe_dump({"tools": sorted(tools)}).rstrip()
        (cards / f"{role}.md").write_text(original[: field.start()] + value + original[field.end() :], encoding="utf-8")

    for role in role_tools:
        (cards / f"{role}.md").write_bytes((CARDS / f"{role}.md").read_bytes())

    async def check():
        row = await mcp.new_run()
        token = mcp.sign(mcp.claims(row))
        async with mcp.server(cards_root=cards, start_lifespan=True) as app, mcp.http_client(app, token) as client:
            await write_control(mcp, client)
        write_card("coder", role_tools["coder"] - {"write_file"})
        async with mcp.server(cards_root=cards, start_lifespan=True) as app, mcp.http_client(app, token) as client:
            assert "write_file" not in await names(client)
            assert (await mcp.call(client, "read_file", path="allowed.txt"))["result_id"]
            with pytest.raises((MCPError, ToolError)):
                await client.call_tool("write_file", {"path": "denied.txt", "text": "hidden"})
            assert not (mcp.root / "denied.txt").exists()
        if invalid == "malformed":
            (cards / "coder.md").write_text("---\ntools: [\n---\n", encoding="utf-8")
        else:
            write_card("coder", role_tools["coder"] | {"undefined_fixture_tool"})
        with pytest.raises((ValueError, yaml.YAMLError)):
            async with mcp.server(cards_root=cards, start_lifespan=True):
                pytest.fail("accepted invalid role card")

    run(check())
