# STATUS

Updated 2026-12-06 ~01:00 UTC (end of the PR (c) session).

## Done
- Merged: PRs #3–#13, #15–#18, and **#19 MCP server (MVP item 6, pilot 2)** on 6 Dec (master 1cdfbe4). Codex coded, Vibe reviewed, Claude gated.
- #19: c1 auth, roles and results; c2 git tools and `fetch_url`; c3 run tools and audit. Fix rounds 2 / 3 (one approved exception) / 1. Final gate Linux 668, Windows 652, ruff clean. Mutation check: 6 of 10 caught, the 3 cap gaps now closed by the locked `test_caps.py`. Run summary: `runs/2026-12-05T1531_mcp-server/summary.md` (local).
- New rules (PLAN + DECISIONS): limit-stop STATUS names the session ID and "idle since"; a limit added in a fix round gets a locked test; test fixtures write LF and the test container's `/tmp` is exec; the server runs as one process until PR (d).

## Where things are
- Branch `chore/end-session-2026-12-06` (this update). No PRs are open.
- Learning PR: `chore/learning-harvest` (worktree `C:\Worktrees\ArgusWatch-learning`, e0451ab) is built but not yet rebased.
- Codex clone `C:\Worktrees\ArgusWatch-codex` is on `feat/mcp-server` (5e7ba3a).

## Next step
1. **Learning PR, in a fresh session (your call).** Already-approved finishing steps: rebase, shared-file text, your Stop-hook Copy-Item, gate, Vibe look, lock its 5 test files with your OK, push + PR. Also add the PR (c) USAGE row, findings.md entries and approvals.md rows.
2. **PR (d):** limits, the `api` service, `PgRunStore` with Postgres transactions, the integration test (item 7).

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`.
- Queued: a `write_text` without `newline=` gate check; a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.

## Waiting for the user
- Pilot 2 verdict: does Codex stay the coder (AGENTS rule 11)?
- The paid extra Claude credits for PR (c), for the summary and the USAGE row.
- Check `runs/nightly/last_run.log` after the 6 Dec 02:00 run.
