# STATUS
## For me
- Where we are: the Codex container runs pytest and Ruff offline from its image (#54, merged).
- What's next: step 4b on `feat/shared-core-4b` (to-do list below), then step 5 (failover).
- What waits for you: a roster bookmark and the 5-hour % line in the vault on 21 Dec; the install during 4b.
- Costs this week: at the 13 Dec start Claude session 6%, week 52% (resets Wed 20:00; `tight: Claude`); Codex 5h 11%, week 15% at the end; Mistral Vibe €3.93 of €255, API €0.02 of €25.50.
- Open risks: more than half of Claude's week is used (builder stays on Sonnet medium, work moves to Codex); the Codex launcher check is broken (top cleanup item).
Date: 2026-12-13.
## Done
- #47 base migration; #48 to #52 step 4a: one source for role instructions, a gate check for stale copies, installed commands, six locked tests.
- Lock rule reworded and three lessons added (#53).
- #54: pytest and Ruff in the Codex image, four locked tests, owner-script and log-cap rules.
## Branch and PRs
- `feat/shared-core-4b` from `github/master` (735f8eb), local only, one log commit; no PR open. `feat/shared-core` and `chore/part3-log-rows` stay local.
- The 13 Dec session closed without `/end-session`: no USAGE row and no HARNESS CHANGES lines for it yet.
## Next
1. Step 4b (below).
2. Step 5 (failover, `docs/plans/step5_failover_brief.md`); then the Codex-vs-Claude comparison and the cleanup PR (first item: `checks/locked/auth/test_auth_pg.py` compares only the database name), then MVP items 8 to 18.
## 4b to-do list
Design: `docs/plans/step4_shared_core_design.md`.
- First: trim the Codex closeout prompt (`docs/prompts/codex/end-session.md`, 3,418 bytes now) so 4b's additions stay under 3,500 characters.
- 4b.1: tags, the applied index, the Claude guide, dated deferrals and `lesson_evidence.py`; `test_lesson_evidence.py` covers all dispositions and role effects.
- 4b.2: extend harvest and event counts: PR trends, recurrence, worked-well, retirement and Dot inventory; `test_harvest_signals.py`, `test_learning_review.py`; the §8 source and bookkeeping updates.
- 4b.3: regenerate outputs, container checks and mutations; builder reruns and rehearses; owner runs the installs; lock, final review and gate; five-day baseline, rollback evidence, 21 Dec handoff.
- The trend alarm compares like with like (design `pr-trend` row).
- Alarm on failed core-event writes (design `core-event-loss` row).
- Design wording: `git mv` for new tests, `git mv -f` for replacements (the 4a.5 and 4b.3 rows).
- The Claude start command's Opus routing matches the roster (Sonnet 5.5 medium by default, Opus 5.5 medium for design-heavy sessions), with PLAN point 20; needs the owner's install.
## Open questions and approvals
- Why the Codex clone holds an env file although AGENTS rule 11 says none (never read it).
- 21 Dec vault check: a roster/core bookmark and the five-hour % left on `_live/usage.md` (4b adds the applied-lessons page and an alarms bookmark, and a bookmark for `docs/learning/autonomy.md` and `docs/learning/fix-rounds.md`).
## To-dos (cleanup PR)
- **TOP PRIORITY, before any launcher script is used for an automatic launch:** `session_host.py` `compose_env()` lacks dummies for `MCP_TOKEN_SECRET`, `WEBAUTHN_RP_ID`, `WEBAUTHN_ORIGIN`, so the connector/MCP inventory check (and `start`) fails; on 13 Dec it passed only with those three added by hand.
- `scripts/codex_image.ps1` runs the live check itself after a rebuild with `ARGUS_REQUIRE_LIVE=1`, and fails the rebuild (offering `-Revert`) unless it gets 13 passed.
- PowerShell mutation check on the host for owner scripts (`scripts/codex_image.ps1` has no mutation coverage: the Codex container has no PowerShell).
- Wrap the coder's `codex exec` launch (`scripts/codex_run.ps1` or a `session_host.py` subcommand): both pre-checks, the 45-min timeout inside the container, the output log; never typed by hand. Log per run: launch method, duration, blocked commands, fix rounds; review at `/end-session`; revert = launch by hand. The same work adds a helper for the gate's `--allow-locked` call, so it is never hand-written (13 Dec).
- Same launcher work: record start time and head; on the next start find a run that never finished (power loss, restart) and offer discard-and-relaunch (13 Dec).
- `session_host.py:244`: resume skips the GitHub base refresh. Codex prompts name the exact model and the start check shows the model picked.
- `backend/app/mcp/run_tools.py`: `MCPError(ErrorData(...))` without `message`. Review prompt: a per-PR focus slot. Codex sandbox: skip socket-needing async tests and `TestClient`.
- Nightly: mark old highs accepted, record highs and mediums, fix the temp-folder cleanup. Routing uses the pace at reset.
- Guard hook: allow `gate ... --allow-locked` on the command line. Gate check for fenced files; ruff format skips `.claude/` and `.vibe/`.
- `claude_task_usage.py` worktree sessions; free-text review locations; #57; vault script, dated balances, hourly sync task (show the command first); optional Claude-vs-Codex head-to-head rule.
- Vibe review time limit (timed out twice at 300 s); gate warning at 150,000 bytes of branch diff; a readable usage file in the Codex clone.
- Guard hook false positive on "config" in sandbox flags (13 Dec).
- `checks/proposed/shared_core/test_lesson_evidence.py` hard-codes Python 3.12 `ast.dump` output (`ASSERTION`): make it compare structure before any Python upgrade.
