# STATUS
## For me
- Where we are: step 4 is done (#55 to #58 merged): one core for all roles, lessons checked at the gate, two new standing rules.
- What's next: step 5 (failover) in a new session.
- What waits for you: the closeout PR; on 21 Dec the vault check.
- Costs this week: Claude week 67% (resets Wed 20:00; `tight: Claude`), session 45%; Codex 71% left (5h and week); Vibe €5.00 of €255, API €0.02; no paid credits used.
- Open risks: the guard still refuses the builder's locked-test gate command; the Codex launcher check is broken.
Date: 2026-12-13.
## Done
- #54 offline tests in the Codex container; #55 and #57 step 4b; #56 guide rename, merge setting, owner-only Claude project files.
- #58: autonomy rule 28, fix-round rule 29, reset-aware Codex start, records in their own PR.
## Branch and PRs
- `chore/closeout-2026-12-13` from `github/master` (3d30505), this closeout; no PR yet.
## Next
1. Step 5 (failover, `docs/plans/step5_failover_brief.md`; design model: GPT-6.3 Astra via the VS Code extension, gpt-6.2-astra high via the container CLI, which is pinned to 0.174.0 and does not offer 6.3; code gpt-6.2-sol medium).
2. Step 4 follow-ups: five-day baseline, rollback evidence, 21 Dec handoff.
3. Codex-vs-Claude comparison, the cleanup PRs, then MVP items 8 to 18.
## Cleanup list
- TOP, one PR: guard hook false positive (so the builder can run the gate with `--allow-locked`) and remove the hook's file-tool exception for the Claude command files.
- TOP, with the launcher: `session_host.py` `compose_env()` lacks three dummies; wrap `codex exec` (pre-checks, timeout, log, find unfinished runs, refuse a missing run summary).
- Gate checks its tools first and says "add Git's usr\bin to PATH". A lock updates lesson evidence paths (or evidence names the test).
- Owner install needed: `/end-session` order (harvest after the lesson check). `learning_review.py` print can fail on a cp1253 console.
- `scripts/codex_image.ps1` runs its live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
- Nightly: accept old highs, record highs and mediums, temp-folder cleanup. `checks/locked/auth/test_auth_pg.py` compares only the database name.
- Guide pointer test does not scan PLAN, MAP or scripts; locked lesson test pins Python 3.12 `ast.dump`; vault script; worktree sessions in `claude_task_usage.py`.
- Deferred: PR trends over completed PRs; a retirement helper for `shared_core/`.
- From the #59 harvest (owner, 13 Dec): the alarm log must never drop alarms (no 3-row cut in `scripts/harvest_check.py`; overflow goes to `docs/learning/alarms.md`, not a run summary).
- From the #59 harvest (owner, 13 Dec): design a regression test or hook for the 10 recurring "known limit" findings.
- Update the pinned Codex CLI in `docker/codex/` so the container offers the same models as the extension (owner rebuild via `scripts/codex_image.ps1`; revert via the image tag).
- Launcher script: check the requested model is in the account's model list before launching, and say so clearly instead of failing after the start.
## Open questions
- Why the Codex clone holds an env file although AGENTS rule 11 says none (never read it).
- 21 Dec vault check: a roster/core bookmark, the five-hour % on `_live/usage.md`, the applied-lessons page, and bookmarks for alarms, `docs/learning/autonomy.md` and `docs/learning/fix-rounds.md`.
