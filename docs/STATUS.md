# STATUS

Updated 2026-12-06 ~01:30 UTC (learning PR session, session ID 8890d52f-f821-4e28-b938-639628a029ae).

## Done
- Merged: PRs #3–#13, #15–#20; **#19 MCP server (MVP item 6, pilot 2)** and #20 (end of the PR (c) session) on 6 Dec (master 6c8a673).
- #19: c1 auth, roles and results; c2 git tools and `fetch_url`; c3 run tools and audit. Fix rounds 2 / 3 (one approved exception) / 1. Final gate Linux 668, Windows 652. PR (c) Claude: 139.2M tokens (main session), €4.18 paid credits; your minutes 600.
- Pilot 2 verdict (you, 6 Dec): provisional yes, Codex stays the coder; item 7's repo lock stays the Claude-only baseline; final verdict after comparing tokens/euros, fix rounds and quality.

## Where things are
- Learning PR: `chore/learning-harvest` in `C:\Worktrees\ArgusWatch-learning`, rebased on master 6c8a673. Done: shared-file text (PLAN, AGENTS, MAP), 15 DECISIONS rows, Stop hook installed (your Copy-Item), USAGE token format (`T <total>`) with 11 new test cases (6 of 6 mutations caught), PR (c) USAGE row, findings #18, approvals rows. `.venv-linux` re-synced to the new lockfile.
- Gate PASS on b33f49e (win 652/0/30, linux 668/0/14; proposed 115 on both). Vibe review: 2 medium, 2 low; you chose A for #1 (W optional, 3 cases, 10 of 10 mutations caught) and no change for #2–#4 (findings #19–#20). Re-check: 1 low, false (`W ?→44` is not a W part, so the Codex no-W path is already pinned). Prompt keys in `runs/2026-12-06T0110_learning-harvest/`.
- Waiting for your lock OK (5 files), then push + PR.
- Codex clone `C:\Worktrees\ArgusWatch-codex` is on `feat/mcp-server` (5e7ba3a).

## Next step
1. **Learning PR:** gate PASS → Vibe review → one lock question (`mkdir checks/locked/learning`, `mkdir checks/locked/scripts`, five `git mv`) → push + PR.
2. **PR (d):** limits, the `api` service, `PgRunStore` with Postgres transactions, the integration test (item 7, Claude-only baseline).

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`.
- Queued: a `write_text` without `newline=` gate check; a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.

## Waiting for the user
- Check `runs/nightly/last_run.log` for the 6 Dec 02:00 run (next session).
- harvest_check alarms (first run, 6 Dec): c2 needed 3 fix rounds (the approved exception); both sessions started at about 52k tokens (cap 40,000). Real or false?
