# STATUS
## For me
- Where we are: the Obsidian dashboard is merged (#66) and live; the guard-hook fix is stopped at a local branch (not installed, no PR), the old hook stays.
- What's next: the small gate docs-list PR, then hook round 4, dashboard follow-ups A/B/C, PR 4.
- What waits for you: merge of #68 (launcher); Astra OK for the hook check; on 21 Dec the vault check.
- Costs this week: Claude week 96% at 16:09 UTC 16 Dec (past the 92% line; resets 20:00 UTC, then pause line 85%); Codex 5h 0%, week 22%; Vibe 2% of its month, API 0% (reset 1 Jan); usage credits off, €0, monthly cap reached.
- Open risks: the staged hook over-refuses plain `$(...)`/`$VAR` commands (found by my own spot check); Vibe times out above about 2,000 lines of diff.
Date: 2026-12-16.
## Done
- #66 Obsidian dashboard: `scripts/vault_sync.py`, `scripts/session_tasks.py`, `docs/roadmap.json`, 175 locked tests, start/end-session commands installed by the owner; vault task runs every 5 minutes.
- Hook fix PR stopped on `feat/guard-hook-fix` (2a01181, local only): 3 Codex rounds, 260-mutant replay 252/260, 55 real test gaps found and killed; fresh independent check not done (two Codex "turn failed" runs); staged copy `docs/staged/guard_paths.py` is not to be installed as is.
- Launcher brief ready (`runs/2026-12-15T2355_launcher-summary/brief.md`); cause found: strict `Mode` and "no `## ` heading after `## Usage`" checks with one vague error.
## Branch and PRs
- #68 open (`feat/launcher-summary`, f2b1427, gated); records on `chore/records-2026-12-16b` (local); `feat/guard-hook-fix` local only.
## Next (new session, in order)
1. Dot update at the start. 2. Launcher PR (under the old hook): clearer refusal reasons, discard of refused attempts, investigate the two "turn failed" runs. 2b. Small PR: `--docs-only` list per PLAN 52 (no `DECISIONS.md`; also the end-session command) plus a format test for the real `docs/roadmap.json`. Until merged, by hand: Vibe on any PR touching AGENTS.md, PLAN.md, DECISIONS.md or `docs/prompts/`. 3. Hook round 4 (Astra medium, your OK): unresolved words count only in command parts that can write; must-stay-allowed corpus of real commands; keep all must-refuse tests; backup the installed hook to `runs/hook-backup/` first. 4. Dashboard follow-ups A (layout, renames, caps, stale readings), B (Now box, task pages, time/cost, estimates), C (phase roadmap, team, suggestions, moved tasks, toasts, template test). 5. Step 5 PR 4 (backup roles).
## Cleanup list additions
- New: `worker_review.py` needs a base option (review a small delta alone); `vibe config` exemption in the hook; Vibe's 3 dashboard lows (read caps, vault containment) go into follow-up A.
- Alarms are never dropped (`harvest_check.py`; `alarms.md` at cap); nightly must alarm on a missing report (15 Dec missed: PC off, `StartWhenAvailable` off); PR trends count merged PRs; install rehearsals show the real root's digest.
- Coder template line and builder diff check for out-of-scope gate/review/hook files (L-20261215-01, approved 15 Dec; lands in PR 4 with full review and gate); known-limit regression check (limit and one over).
- Codex container `init: true`; hostile-task fence test reads logs as UTF-8; gate checks its tools first; lock updates lesson evidence paths; `learning_review.py` cp1253 print; `codex_image.ps1` live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
- Nightly: accept old highs (4 high, 10 medium on 13 Dec), temp cleanup; `test_auth_pg.py` database-name compare; guide pointer test; lesson test `ast.dump`; worktree sessions in `claude_task_usage.py`; by-task-type mode recommendation; watch start-up context size.
- For PR 6 (budget ladder): ChatGPT has one usage meter shared by chat and Codex; the ladder must count that.
- Added 16 Dec (detail: `docs/learning/roadmap-additions.md`): efficiency and mutation rules; Dot update contents; follow-up A/B/C items; context tracking, scorecard, idea library, tool catalog, scout pilot; every finding ends in a change or a dated reason.
- Also added: nightly timeouts, zero-coverage alarm, new-commits-only scan, check of the 4 highs; second-model mistake counter; `PYTHONUTF8` logs; Developer Mode (optional); retire the 4, 5 and 6 Dec lessons; PR 4 takes the mutation lesson too.
- Cleanup also: tighten the Codex `deny_read` test so an extra wildcard fails (locked; normal lock approval).
## Open questions and approvals
- Waiting: merge of #68; Astra OK for round 4. Hook check brief: honest rewording (defensive check of our own hook) is fine; if Codex still refuses (the two 16 Dec failures were its cybersecurity policy), propose Vibe or Claude.
- Nightly of 16 Dec exists: 0 of 356 parts reviewed, tests timed out on all 5 branches.
- 21 Dec vault: roster/core bookmark, five-hour % on `_live/usage.md`, alarms, `autonomy.md`, `fix-rounds.md`; step 4 baseline and rollback evidence, Codex-vs-Claude comparison, MVP items 8 to 18.
