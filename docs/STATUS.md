# STATUS

Updated 2026-12-06 ~01:45 UTC (end of the learning PR session, 8890d52f).

## Done
- Merged: PRs #3–#13, #15–#21. #19 MCP server (item 6, pilot 2), #20 end of the PR (c) session, **#21 learning harvest** (master 20ec70f).
- #21: `docs/learning/`, `docs/USAGE.md`, `scripts/gate`, `build_prompt.py`, `harvest_check.py`, Stop hook (live), PLAN points 23–27, AGENTS rules 14–16, 15 DECISIONS rows; 5 tests locked; gate Windows 767 / Linux 783.
- Pilot 2: provisional yes (Codex stays the coder; final verdict after item 7's Claude-only baseline). Claude paid credits: PR (c) €4.18, this session €6.46 (€10.64 of €20).
- Learning worktree removed; merged local branches deleted.

## Where things are
- Branch `chore/end-session-2026-12-06b` (this update; PLAN point 28, AGENTS rule 11 note, 2 DECISIONS rows). No other PRs open.
- Codex clone `C:\Worktrees\ArgusWatch-codex` is on `feat/mcp-server` (5e7ba3a); fetch master into it before PR (d).

## Next step
0. **Resume point (6 Dec, budget mode):** branch chore/budget-mode-cleanup (main checkout 98d35f2, clone same). Codex hard run (sub-tasks 1-3) in progress, run folder runs/2026-12-06T1050_budget-cleanup; then easy run (4-6), gates, Vibe, push + PR. Claude weekly 100%, credits €19.91 at start; Codex 5h 0%, W 44% at start.
1. Next session: run `/context` first and decide the start-token cap (sessions start at ~52k vs the 40,000 cap).
2. **PR (d):** limits, the `api` service, `PgRunStore` with Postgres transactions, the integration test (item 7, Claude-only baseline for the pilot 2 comparison).

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`.
- Queued: a `write_text` without `newline=` gate check; a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.
- Skill candidates at "draft due": Vibe review run (10), Codex run (6), clone sync (6), proposed to lock (5), STATUS resume commit (10).

## Waiting for the user
- Merge this end-session PR.
- Check `runs/nightly/last_run.log` for the 6 Dec 02:00 run (next session).
- Start-token alarms (52,083 and 52,285 vs 40,000): decide after `/context`.
