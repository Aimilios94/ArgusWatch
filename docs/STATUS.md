# STATUS

Updated 2026-12-06 ~01:30 UTC (learning PR session, session ID 8890d52f-f821-4e28-b938-639628a029ae).

## Done
- Merged: PRs #3–#13, #15–#20; **#19 MCP server (MVP item 6, pilot 2)** and #20 (end of the PR (c) session) on 6 Dec (master 6c8a673).
- #19: c1 auth, roles and results; c2 git tools and `fetch_url`; c3 run tools and audit. Fix rounds 2 / 3 (one approved exception) / 1. Final gate Linux 668, Windows 652. PR (c) Claude: 139.2M tokens (main session), €4.18 paid credits; your minutes 600.
- Pilot 2 verdict (you, 6 Dec): provisional yes, Codex stays the coder; item 7's repo lock stays the Claude-only baseline; final verdict after comparing tokens/euros, fix rounds and quality.
- **Learning PR #21 open** (`chore/learning-harvest`, 44c64ee + this STATUS): rebased on master; shared-file text (PLAN, AGENTS, MAP), 15 DECISIONS rows, Stop hook installed, USAGE token format (`T <total>`, weekly part optional), PR (c) USAGE row, findings #18–#20, approvals rows; 5 test files locked (115 cases). Gate PASS: Windows 767/0/30, Linux 783/0/14. Vibe: 2 medium, 2 low (#1 fixed with option A, #2–#4 rejected); re-check 1 low, false.

## Where things are
- PR #21 waits for your merge. Worktree `C:\Worktrees\ArgusWatch-learning`; run folder (local) `runs/2026-12-06T0110_learning-harvest/` there.
- After the merge, the Stop hook is live in `C:\Projects\ArgusWatch` once master is pulled; `/end-session` then runs `scripts/harvest_check.py`.
- Codex clone `C:\Worktrees\ArgusWatch-codex` is on `feat/mcp-server` (5e7ba3a); fetch master into it before PR (d).

## Next step
1. Your merge of #21.
2. **PR (d):** limits, the `api` service, `PgRunStore` with Postgres transactions, the integration test (item 7, Claude-only baseline for the pilot 2 comparison).

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`.
- Queued: a `write_text` without `newline=` gate check; a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.

## Waiting for the user
- Merge PR #21.
- Check `runs/nightly/last_run.log` for the 6 Dec 02:00 run (next session).
- harvest_check alarms (first run, 6 Dec): c2 needed 3 fix rounds (the approved exception); both sessions started at about 52k tokens (cap 40,000). Real or false? If false, they go to the `dot.md` "False alarms" table; if the cap is wrong, raising it is a HARNESS CHANGES line with your yes.
- Your minutes for this session (for its USAGE row at `/end-session`).
