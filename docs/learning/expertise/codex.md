# Codex expertise

A codebase guide to paste into Codex prompts.
Updated after each Codex run (last: 13 Dec 2026, step 5 launcher).
CAP: at most 40 lines and 3,000 characters.

## Paths
- `backend/app/mcp/`: MCP server.
- `backend/app/hooks/`: result limit.
- `backend/app/runs/`: run folders and store.
- `backend/app/agents/cards/`: role cards with a `tools:` list, each card at most 2,000 chars.
- `checks/locked/`: read-only tests; they are the target.
- `runs/<ts>_<slug>/`: gitignored run folder.
- `docs/mcp-tools.md`: tool reference.

## Conventions
- Test and lint only with `/opt/checks` (`timeout 60 /opt/checks/bin/python -m pytest <files>`, `/opt/checks/bin/ruff`), never a copy in `runs/`; if missing, say so and skip.
- After `uv.lock` changes the host rebuilds with `scripts\codex_image.ps1`, which downloads `wheels/` for the build.
- No new dependencies.
- Never read `.env`. Don't commit (`.git` is read-only).
- Small modules. Fixed error texts that never echo input.
- Recovery: every unfinished state needs an exit that works after the head moves; test fail, commit, relaunch.
- Test fixtures must write LF (`newline="\n"` or `write_bytes`): `write_text` gives CRLF on Windows.
- A limit you add in a fix round needs a proposed test in the same round (boundary passes, one over refused).

## Sandbox quirks
- No network, every socket refused, so async tests stall: run only sync tests; the gate sends failures.
- Ignore ruff EXE001/EXE002 on the Windows mount.

## MCP rules from c1
- Long output goes through `Results.save`.
- Over 1 MiB raises `ResultTooLarge` and returns "Result too large."
- Outside text only as quoted data.
- `read_file` keeps raw text.
- Every module must import on Windows; Linux-only behaviour may refuse on Windows. The owner's console is cp1253: print must replace unencodable characters.

## Tests and gate (6 Dec)
- If a brief contradicts a locked test, stop and say which; never change it. A new feature never switches off an existing check. Before a spec, list the locked pins it touches (exit codes, key sets) and keep changes additive. Socket-opening async tests and Starlette `TestClient` hang here: leave them out (deselect by name) and say so; the host re-checks those mutations.
- The gate flags `write_text` / text-mode `open` without `newline=`: pass `newline="\n"`.
- A proposed test must be able to fail: assert the exact value, not the constant the code uses. It must also pass from `checks/locked/`: never read or copy files under `checks/proposed/`.
