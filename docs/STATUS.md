# STATUS
## For me
- Where we are: step 5 PRs 1 and 2 are merged (#61, #62); the task launcher exists but is not yet used by anything.
- What's next: PR 3 (lock and gate helper) in a new session tomorrow.
- What waits for you: merge the closeout PR; on 21 Dec the vault check.
- Costs this week: Claude week 72% (resets Wed 20:00; `tight: Claude`; pause at 85%); Codex 23% of 5h used, week 41%; Vibe about €5.05 of €255; no paid credits.
- Open risks: quota pause/resume and the `/model` picker match are untested live; the guard still refuses the locked-test gate command (scratch script).
Date: 2026-12-13.
## Done
- #60 step 5 design, #61 Codex CLI 0.177.4 and inert settings, #62 `scripts/launch_task.py` with recovery (two fix rounds); records, lesson L-20261213-10 and guide lines on `chore/records-step5-pr1`.
## Branch and PRs
- `chore/records-step5-pr1` (this closeout PR). No code PR open.
## Next: PR 3
1. Gate helper for approved locks, from `docs/plans/step5_failover_design.md` (section 1 "Gate with approved locks", PR 3 row). Includes an owner command install.
2. Run it as before: Codex codes, tests and rehearses; Vibe reviews; Claude checks, gates, asks. Ask only for locks + push (one question), owner steps and problems.
3. One or two PRs per session; rehearse the failure path across a commit; log Claude % and owner minutes per PR.
4. First real launcher use: verify quota pause/resume and `/model` picker parity. PR 3 has no Codex model check of its own.
- Also due: step 4 five-day baseline and rollback evidence; 21 Dec handoff; then the Codex-vs-Claude comparison, cleanup PRs, MVP items 8 to 18.
- Codex image rollback: `scripts/codex_image.ps1 -Revert`; older image `arguswatch-codex:pre-checks-20261213`; the `pre-checks` tag blocks the next rebuild.
## Cleanup list
- FIRST cleanup PR after step 5 (owner): alarms are never dropped (`scripts/harvest_check.py`; `alarms.md` is at its cap).
- Then one PR: guard hook false positive (gate with `--allow-locked`; "Vibe" inside text) and the hook's file-tool exception for the Claude command files.
- Codex container: `init: true` so finished helpers stop staying as zombies. Hostile-task fence test reads logs as UTF-8 (until then `PYTHONUTF8=1`).
- Gate checks its tools first and names Git's `usr\bin`; a lock updates lesson evidence paths; owner install for the `/end-session` order; `learning_review.py` cp1253 print.
- `codex_image.ps1` runs its live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
- Nightly: accept old highs, record highs and mediums, temp cleanup. `test_auth_pg.py` compares only the database name. Guide pointer test skips PLAN, MAP, scripts; lesson test pins 3.12 `ast.dump`; vault script; worktree sessions in `claude_task_usage.py`.
- Deferred: PR trends; a retirement helper for `shared_core/`. From #59: a test or hook for the recurring "known limit" findings.
## Open questions and approvals
- 21 Dec vault: roster/core bookmark, five-hour % on `_live/usage.md`, applied-lessons page, bookmarks for alarms, `autonomy.md`, `fix-rounds.md`.
- Waiting: merge of the closeout PR.
