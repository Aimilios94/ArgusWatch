"""Contract:
Shared conftest MCP server with c2 registered. MCP tools save_note(text: str)
    returns note_id, log_action(action: str, result: str) returns action_id,
    ask_human(question: str) returns question_id and status "pending",
    read_file(path: str) returns result_id.
backend.app.runs.folders.Run.add_state(agent: str, finding: dict) stores notes and
    questions in state.json under the verified role. Note records have kind="note",
    id, text, at. Question records have kind="question", id, question, status, at.
    Run.add_step(step: str, agent: str, tool: str, result: str, cost: float)
    writes steps.yaml. For log_action, tool="log_action", with JSON result holding
    id, action and result. Automatic tool audit rows use the tool name and JSON
    result with status "ok" or "refused". Every timestamp is UTC ISO 8601.
    backend.app.runs.store.MemoryRunStore.snapshot() returns run_step rows with run ID.
    backend.app.mcp.server.create_app accepts optional async deliver_question as
    declared in conftest. ask_human persists its record without invoking delivery.
fastmcp.exceptions.ToolError signals a refused MCP call. yaml.safe_load(text) reads steps.
"""

import json

import pytest
import yaml
from fastmcp.exceptions import ToolError
from fastmcp.tools.function_tool import FunctionTool
from mcp import MCPError


def state(row):
    return json.loads((row.path / "state.json").read_text(encoding="utf-8"))


def steps(row):
    return yaml.safe_load((row.path / "steps.yaml").read_text(encoding="utf-8"))


def test_save_note_is_run_scoped(run, mcp):
    async def check():
        first = await mcp.new_run("researcher")
        other = await mcp.new_run("researcher")
        async with mcp.server(include_c2=True) as app:
            async with mcp.client(app, mcp.claims(first, "researcher")) as client:
                reply = await mcp.call(client, "save_note", text="note for the first run")
                assert reply["note_id"]
            async with mcp.client(app, mcp.claims(other, "researcher")) as client:
                other_reply = await mcp.call(client, "save_note", text="note for the second run")
                assert other_reply["note_id"] and other_reply["note_id"] != reply["note_id"]
        for row, identifier, label in (
            (first, reply["note_id"], "first"),
            (other, other_reply["note_id"], "second"),
        ):
            assert state(row) == {
                "researcher": [
                    {
                        "kind": "note",
                        "id": identifier,
                        "text": f"note for the {label} run",
                        "at": mcp.datetime().isoformat(),
                    }
                ]
            }

    run(check())


def test_log_action_records_verified_identity(run, mcp):
    async def check():
        other = await mcp.new_run("reviewer")
        async with mcp.active("orchestrator", include_c2=True) as (client, row):
            reply = await mcp.call(client, "log_action", action="fixture review", result="review completed")
            saved = [
                step
                for step in steps(row)
                if step["tool"] == "log_action" and json.loads(step["result"]).get("id") == reply["action_id"]
            ]
            (record,) = saved
            assert reply["action_id"]
            assert record["agent"] == "orchestrator"
            assert record["at"] == mcp.datetime().isoformat()
            assert json.loads(record["result"]) == {
                "id": reply["action_id"],
                "action": "fixture review",
                "result": "review completed",
            }
            assert {"run": row.id, **record} in mcp.store.snapshot()["run_step"]
            assert steps(other) == []

    run(check())


def test_ask_human_stores_pending_question(run, mcp):
    calls = []

    async def deliver(*args, **kwargs):
        calls.append((args, kwargs))

    async def check():
        row = await mcp.new_run("orchestrator")
        async with (
            mcp.server(include_c2=True, deliver_question=deliver) as app,
            mcp.client(app, mcp.claims(row, "orchestrator")) as client,
        ):
            reply = await mcp.call(client, "ask_human", question="Choose the fixture option?")
            assert reply["question_id"] and reply["status"] == "pending"
        assert state(row) == {
            "orchestrator": [
                {
                    "kind": "question",
                    "id": reply["question_id"],
                    "question": "Choose the fixture option?",
                    "status": "pending",
                    "at": mcp.datetime().isoformat(),
                }
            ]
        }
        assert calls == []

    run(check())


def test_authenticated_tool_calls_are_audited(run, mcp):
    canary = "synthetic file payload"
    (mcp.root / "allowed.txt").write_text(canary, encoding="utf-8")

    async def check():
        async with mcp.active(include_c2=True) as (client, row):
            assert (await mcp.call(client, "read_file", path="allowed.txt"))["result_id"]
            with pytest.raises(ToolError):
                await client.call_tool("read_file", {"path": "missing.txt"})
            records = [entry for entry in steps(row) if entry["tool"] == "read_file"]
            payload_leaked = any(canary in entry["result"] for entry in records)
            assert not payload_leaked
            assert [json.loads(entry["result"])["status"] for entry in records] == ["ok", "refused"]
            assert all(entry["agent"] == "coder" and entry["at"] == mcp.datetime().isoformat() for entry in records)
            persisted = mcp.store.snapshot()["run_step"]
            assert all({"run": row.id, **entry} in persisted for entry in records)

    run(check())


def test_interleaved_c2_mutation_and_role_denial_audited(run, mcp, monkeypatch):
    import asyncio

    payload = "private-note-audit-fixture"
    entered = []
    real_run = FunctionTool.run

    async def observe(self, arguments):
        if self.name == "save_note":
            entered.append(arguments["text"])
        return await real_run(self, arguments)

    monkeypatch.setattr(FunctionTool, "run", observe)

    async def check():
        coder = await mcp.new_run()
        reviewer = await mcp.new_run("reviewer")
        tokens = [mcp.sign(mcp.claims(coder)), mcp.sign(mcp.claims(reviewer, "reviewer"))]
        async with (
            mcp.server(include_c2=True, start_lifespan=True) as app,
            mcp.http_client(app, tokens[0]) as writer,
            mcp.http_client(app, tokens[1]) as reader,
        ):
            assert "save_note" in {t.name for t in await writer.list_tools()}
            assert "save_note" not in {t.name for t in await reader.list_tools()}

            async def refuse():
                with pytest.raises((ToolError, MCPError)):
                    await reader.call_tool("save_note", {"text": payload}, meta={"run_id": coder.id, "role": "coder"})

            first, _, second = await asyncio.gather(
                mcp.call(writer, "save_note", text=payload + "-1"),
                refuse(),
                mcp.call(writer, "save_note", text=payload + "-2"),
            )
            assert {r["id"] for r in state(coder)["coder"]} == {first["note_id"], second["note_id"]}
            assert state(reviewer) == {}
            assert sorted(entered) == [payload + "-1", payload + "-2"]
            for row, role, statuses in ((coder, "coder", ["ok", "ok"]), (reviewer, "reviewer", ["refused"])):
                audits = [s for s in steps(row) if s["tool"] == "save_note"]
                assert [json.loads(s["result"])["status"] for s in audits] == statuses
                assert all(s["agent"] == role for s in audits)
                raw = (row.path / "steps.yaml").read_text(encoding="utf-8")
                assert all(secret not in raw for secret in [*tokens, payload])

    run(check())


@pytest.mark.parametrize(
    "tool,field,cap",
    [
        ("save_note", "text", 8000),
        ("ask_human", "question", 2000),
        ("log_action", "action", 2000),
        ("log_action", "result", 2000),
    ],
)
def test_run_tool_character_limits(run, mcp, tool, field, cap):
    """limits.MAX_NOTE_CHARS = 8000, MAX_QUESTION_CHARS = 2000, MAX_ACTION_CHARS = 2000,
    MAX_ACTION_RESULT_CHARS = 2000. Refusals may append their required audit row only.
    """

    async def check():
        async with mcp.active(include_c2=True) as (client, row):
            args = {"action": "fixture", "result": "ok"} if tool == "log_action" else {}
            args[field] = "é" * cap
            reply = await mcp.call(client, tool, **args)
            key = {"save_note": "note_id", "ask_human": "question_id", "log_action": "action_id"}[tool]
            assert reply[key]

            def records():
                return [
                    data
                    for step in steps(row)
                    if step["tool"] == "log_action" and "id" in (data := json.loads(step["result"]))
                ]

            before = state(row), records()
            entries = before[1] if tool == "log_action" else before[0]["coder"]
            assert any(r["id"] == reply[key] and r[field] == args[field] for r in entries)
            args[field] += "é"
            with pytest.raises(ToolError):
                await client.call_tool(tool, args)
            assert (state(row), records()) == before

    run(check())
