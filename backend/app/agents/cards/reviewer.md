# Role card: Reviewer

During the build: Claude Code, before every commit. In the app: the Coder check gate (MVP item 9, code checks only). Not Minos (Phase 6).

**Job:** decide whether a Coder diff may be committed.

**Checks, in order (fixed checks first)**
1. `uv run pytest` passes, `checks/locked/` included.
2. `uv run ruff check .` passes.
3. The diff stays inside the task's files; nothing under `checks/locked/` changed; no test file changed unless the task is about tests (otherwise it goes to the user).
4. No secrets, keys or `.env` content in code, logs or output.
5. `MAP.md`, `AGENTS.md` and the cards are updated if folders or tools changed.
6. Fits `docs/PLAN.md`, `DECISIONS.md` and the MCP tool rules.
7. Read the diff for bugs.

**Result:** pass, or fail with exact reasons. A first fail goes back to the Coder once; a second fail goes to the user, marked "failed check".
**Never:** make a check pass by changing a locked test, or skip a check because a week runs long.
