# STATUS
## For me
- Where we are: step 4a (the shared core) is finished and merged (#48 to #52); the gate on `master` is green again.
- What's next: a small PR so Codex can run tests and Ruff itself, then step 4b, then step 5 (failover).
- What waits for you: push and merge this closeout PR; a roster bookmark and the 5-hour % line in the vault on 21 Dec.
- Costs this week: Claude session 10%, week 50% (resets Wed 20:00; would run out Tue night: `tight: Claude`); Codex 5h 12%, week 13%; Mistral Vibe €3.91 of €255, API €0.02 of €25.50.
- Open risks: Claude's week is half used with 4 days left (builder stays on Sonnet medium, work moves to Codex); review prompts run close to their size and time limits; the hourly vault sync task is not created.
Date: 2026-12-12.
## Done
- #47 base migration; #48 to #52 step 4a: one source for role instructions, a gate check for stale copies, installed commands, six locked tests.
- Lock rule reworded and three lessons added (this closeout).
## Branch and PRs
- `chore/end-session-2026-12-12` from `github/master` (67b6cd0); no other PR open. `feat/shared-core` and `chore/part3-log-rows` stay local (unmerged by history; content is on `master`).
## Next
1. Codex container: pytest and Ruff offline (`docker/codex/`), a small PR before 4b.
2. Step 4b (design phases 4b.1 to 4b.3), with the `core-event-loss` alarm; fix the design's `git mv -f` wording in its 4a.5 and 4b.3 rows.
3. Step 5 (failover, `docs/plans/step5_failover_brief.md`); then the Codex-vs-Claude comparison and the cleanup PR (first item: `checks/locked/auth/test_auth_pg.py` compares only the database name), then MVP items 8 to 18.
## Open questions and approvals
- Why the Codex clone holds an env file although AGENTS rule 11 says none (never read it).
- Waiting: push and PR of this closeout.
- 21 Dec vault check: a roster/core bookmark and the five-hour % left on `_live/usage.md` (4b adds the applied-lessons page and an alarms bookmark).
## To-dos (cleanup PR)
- **TOP PRIORITY, before any launcher script is used for an automatic launch:** `session_host.py` `compose_env()` lacks dummies for `MCP_TOKEN_SECRET`, `WEBAUTHN_RP_ID`, `WEBAUTHN_ORIGIN`, so the connector/MCP inventory check (and `start`) fails; on 13 Dec it passed only with those three added by hand.
- After the new Codex image passes: delete the leftover `runs/2026-12-12T1918_shared-core-4a2/test-deps` from the Codex clone.
- `scripts/codex_image.ps1` runs the live check itself after a rebuild with `ARGUS_REQUIRE_LIVE=1`, and fails the rebuild (offering `-Revert`) unless it gets 13 passed.
- PowerShell mutation check on the host for owner scripts (`scripts/codex_image.ps1` has no mutation coverage: the Codex container has no PowerShell).
- Wrap the coder's `codex exec` launch (`scripts/codex_run.ps1` or a `session_host.py` subcommand): both pre-checks, the 45-min timeout inside the container, the output log; never typed by hand. Log per run: launch method, duration, blocked commands, fix rounds; review at `/end-session`; revert = launch by hand.
- `session_host.py:244`: resume skips the GitHub base refresh. Codex prompts name the exact model and the start check shows the model picked.
- `backend/app/mcp/run_tools.py`: `MCPError(ErrorData(...))` without `message`. Review prompt: a per-PR focus slot. Codex sandbox: skip socket-needing async tests and `TestClient`.
- Nightly: mark old highs accepted, record highs and mediums, fix the temp-folder cleanup. Routing uses the pace at reset.
- Guard hook: allow `gate ... --allow-locked` on the command line. Gate check for fenced files; ruff format skips `.claude/` and `.vibe/`.
- `harvest_check.py` crashes printing alarms on the cp1253 console. `claude_task_usage.py` worktree sessions; free-text review locations; #57; vault script, dated balances, hourly sync task (show the command first); optional Claude-vs-Codex head-to-head rule.
- Vibe review time limit (timed out twice at 300 s); gate warning at 150,000 bytes of branch diff; a readable usage file in the Codex clone.
