# STATUS
## For me
- Where we are: step 5 PR 1 is open as #61, reviewed and fully gated on `8bad608`. The design docs (#60) are merged.
- What's next: you merge #61, then PR 2 in a new session.
- What waits for you: merge #61; on 21 Dec the vault check.
- Costs this week: Claude week 71% (resets Wed 20:00; `tight: Claude`; pause at 85%), session 3% after the 20:20 reset; Codex 30% of 5h left (resets 21:10 UTC), 65% of week; Vibe €5.03 of €255 at the session start, API €0.02; no paid credits used.
- Open risks: the guard still refuses the builder's locked-test gate command (run from a one-line scratch script).
Date: 2026-12-13.
## Done
- #54 to #60 merged: step 4, the autonomy and fix-round rules, the closeout, the step 5 design.
- PR 1 (#61): Codex CLI 0.177.4 (image rebuilt and accepted; GPT-6.3 Astra listed and answering), seven inert compose settings, rule 11 wording, `docs/codex-ide.md`, two locked tests in `checks/locked/step5/`.
## Handoff: step 5
- Design: `docs/plans/step5_failover_design.md` (brief beside it). 8 PRs; PR 2 (launcher) is next and depends on PR 1.
- How we run PRs 2 to 8 (owner, 13 Dec):
  - Codex does code, tests and rehearsals; Vibe reviews; Claude only checks, gates and asks. Short messages.
  - New session every 1-2 PRs, with the handoff here first.
  - Parallel Codex work only where a PR clearly does not depend on the one being gated (e.g. PR 3 beside PR 2). If an overlap forces rework, log it and stop overlapping.
  - Contact the owner only for approvals, owner steps (rebuild, installs, Dot) and problems; batch them.
  - Pause at 85% of Claude's week with STATUS written; continue after Wed 20:00.
  - Log Claude % used and owner minutes per PR; review at `/end-session`.
- Still in force: one approval per PR (lock moves, push/PR, rehearsal results), then the owner merges. If PR 2 or 6 passes 170k assembled characters, split it and say so in one line.
- Rollback for the Codex image: `scripts/codex_image.ps1 -Revert` (to 0.174.0). Older image kept as `arguswatch-codex:pre-checks-20261213`; `pre-step5` also holds 0.174.0. The `pre-checks` tag blocks the next rebuild until removed.
## Per PR
| PR | Claude week | Owner minutes |
|---|---|---|
| Design (#60) | 67% at 18:45 UTC, 69% at the next session start | about 45 |
| 1 (#61) | 69% to 71% (includes #60's review and gate) | about 30 |
## Pending records rows
For a records PR; archive `docs/learning/routing.md` first (at 140 lines).

Design session, run folder `runs/2026-12-13T1900_step5-design/`:
- routing: `gpt-6.3-astra` refused, 0 tokens, 18:52:11-18:52:14. Design `gpt-6.2-astra` high (planned 6.3), 101,262, 18:54:11-19:00:08, 5h left 71 to 42%, week 71 to 67. Revision `gpt-6.2-sol` medium, 67,515, 19:22:39-19:26:18, 5h 42 to 39, week 67 to 66; started 108 min before reset, usual cost unknown. Fix rounds 0.
- reviews: Mistral Large 4 medium, 25,678 tokens 15 s and 27,604 tokens 21 s, 0 findings, cost reported 0.0.
- Claude builder, Sonnet 5.5 medium: 120,489 tokens without cache reads, 4,937,290 total, 18:50:55-19:29:37.
- approvals: design start (yes); swap to 6.2 astra (yes); nine suggestions (accepted, one changed); 8-PR list with combined approvals (yes).
- autonomy, done alone: branch, local commits, two reviews, connector check, replacing and restoring the clone's copy of the design. Asked: design start, model swap.
- findings: the container CLI lacks 6.3; the backup image tag blocks a rebuild; the guard hook blocks an inline script that only names the reviewer.
- also: `docs/learning/expertise/codex.md` review; DECISIONS rows for the design answers (show the owner first).

PR 1 session, run folder `runs/2026-12-13T1945_step5-pr1/`:
- routing: code `gpt-6.2-sol` medium, 59,097, 19:43:56-19:47:44, 5h used 61 to 65%, week 34 to 35; started 86 min before reset. Mutation check `gpt-6.2-sol` medium, 64,081, 19:49:58-19:52:40, 5h 65 to 68. Smoke turn `gpt-6.3-astra` high, 1,118. Three hostile-task test runs, tokens not reported. Fix rounds 0. Claude builder tokens: n/a.
- reviews (Mistral Large 4; tokens not read): design head 3dd61af clean; 91963b6 clean; ea25ab6 2 lows (both real, fixed); c1e0bb2 clean; 8bad608 clean.
- mutation: 22/25 new tests, 24/25 with locked, 1 equivalent.
- approvals: docs PR and PR 1 start (yes); Astra turn (yes); PR 1 locks, gate, push and PR (yes). Nightly views agreed.
- autonomy, done alone: branches, local commits, two Codex launches, reviews, rehearsals, lesson evidence refresh, two low fixes.
- findings: the lock rehearsal caught lesson L-20261213-06's stale digests; the hostile-task test reads logs in cp1252; the owner reported the rebuild as done before running it, so image IDs are checked before acceptance.
- harness changes: Codex CLI 0.174.0 to 0.177.4 (newer models; measured by the fence checks); rule 11 wording (matches the mask; no measure beyond the locked test).
## Next
1. Step 5 PR 2.
2. Step 4 follow-ups: five-day baseline, rollback evidence, 21 Dec handoff.
3. Codex-vs-Claude comparison, the cleanup PRs, then MVP items 8 to 18.
## Cleanup list
- TOP, one PR: guard hook false positive (so the builder can run the gate with `--allow-locked`) and remove the hook's file-tool exception for the Claude command files.
- Hostile-task fence test: read the container logs as UTF-8 (`checks/locked/codex/test_codex_fence_live.py` `sh`/`git` use the console encoding; until then run it with `PYTHONUTF8=1`).
- Launcher, in step 5 PR 2: model-list check, wrap `codex exec` (pre-checks, timeout, log, find unfinished runs, refuse a missing run summary).
- Gate checks its tools first and says "add Git's usr\bin to PATH". A lock updates lesson evidence paths (or evidence names the test).
- Owner install needed: `/end-session` order (harvest after the lesson check). `learning_review.py` print can fail on a cp1253 console.
- `scripts/codex_image.ps1` runs its live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
- Nightly: accept old highs, record highs and mediums, temp-folder cleanup. `checks/locked/auth/test_auth_pg.py` compares only the database name.
- Guide pointer test does not scan PLAN, MAP or scripts; locked lesson test pins Python 3.12 `ast.dump`; vault script; worktree sessions in `claude_task_usage.py`.
- Deferred: PR trends over completed PRs; a retirement helper for `shared_core/`.
- From the #59 harvest (owner, 13 Dec): the alarm log must never drop alarms (no 3-row cut in `scripts/harvest_check.py`; overflow goes to `docs/learning/alarms.md`, not a run summary).
- From the #59 harvest (owner, 13 Dec): design a regression test or hook for the 10 recurring "known limit" findings.
## Open questions
- 21 Dec vault check: a roster/core bookmark, the five-hour % on `_live/usage.md`, the applied-lessons page, and bookmarks for alarms, `docs/learning/autonomy.md` and `docs/learning/fix-rounds.md`.
