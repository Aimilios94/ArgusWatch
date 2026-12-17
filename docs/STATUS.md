# STATUS
## For me
- Where we are: the gate docs-list PR (#70) is merged; hook round 4 is done but not safe enough, so nothing is installed and the old hook stays.
- What's next: your choice on the hook (below), then dashboard follow-ups A/B/C and PR 4.
- What waits for you: the hook choice; on 21 Dec the vault check. Nothing to install or gate right now.
- Costs this week: Codex 5h 32%, week 35%; Claude week 2% at the last reading (07:39 UTC 17 Dec or earlier); Vibe 2% of its month; no paid credits.
- Open risks: round 4 lets through some writes that round 3 refused; Vibe did not catch them.
Date: 2026-12-17.
## Dot: relay this
Gate PR #70 is merged. Hook round 4: the new rule allows all 14 everyday commands, but the independent check found 20 commands that can write into protected folders and are now let through (for example `uv run pytest --junitxml="$OUT"`, or `cd "$D" && touch "$PWD/file"`). By reading its code (not run), today's installed hook lets those through too, so nothing got worse on this PC; nothing was installed or pushed. Choose: (A, recommended) one more round with a narrower rule: a variable is ignored only for echo, printf, pwd and plain readers, never for pytest, ruff or git options, and the folder stays unknown after `cd` to a variable; (B) drop variable tracking from this PR and ship only the three original fixes (no stricter than today's hook on variables, and it removes must-refuse tests); (C) go back to the design. If A: does Sol still write, or Astra?
## Done
- #70: docs-only gate scope, roadmap format test, Vibe review reuse for lock commits; end-session and review-gate commands installed. Gate PASS on e717c8a (Windows 1999, Linux 2031); builder mutation 250/270.
- Hook round 4 on `feat/guard-hook-fix` (eb16a00, local only): Sol's code, Vibe clean, Astra medium independent check, proposed tests 785 passed and 23 skipped on Windows. Mutation score 77.8% (builder), 82.2% (Astra): below 90%.
## Branch and PRs
- `feat/guard-hook-fix` local only (old round 3 head kept as `backup/guard-hook-r3`); records on `chore/records-2026-12-16c` (local, no PR yet).
## Next
1. Hook: your choice above. Before any install: fix the gaps, run the must-stay-allowed corpus, back up the installed hook to `runs/hook-backup/`; then the lock moves (`approved_gate.py prepare`), gate and `Copy-Item` need you at the PC.
2. Dashboard follow-ups A (layout, renames, caps, stale readings), B (Now box, task pages, time/cost, estimates), C (phase roadmap, team, suggestions, moved tasks, toasts, template test).
3. Step 5 PR 4 (backup roles).
4. Records PR for this session.
## Cleanup list additions
- Known refusal by your rule: a write through a variable, such as `git -C $C fetch` or `git commit -m "$(cat msg)"`, is refused by the new hook; use literal paths, or say if it should be allowed.
- `approved_gate.py prepare` now takes `--accept-finding`; the new hook's strict form does not allow it (your call for the hook PR).
- Four untested spots from #70: linked parent review folder, `--scope` on docs-only, malformed accepted list, rename options on non-docs gates.
- New: `worker_review.py` needs a base option (review a small delta alone); `vibe config` exemption in the hook; Vibe's 3 dashboard lows (read caps, vault containment) go into follow-up A.
- Alarms are never dropped (`harvest_check.py`; `alarms.md` at cap); nightly must alarm on a missing report (15 Dec missed: PC off, `StartWhenAvailable` off); PR trends count merged PRs; install rehearsals show the real root's digest.
- Coder template line and builder diff check for out-of-scope gate/review/hook files (L-20261215-01, approved 15 Dec; lands in PR 4 with full review and gate); known-limit regression check (limit and one over).
- Codex container `init: true`; hostile-task fence test reads logs as UTF-8; gate checks its tools first; lock updates lesson evidence paths; `learning_review.py` cp1253 print; `codex_image.ps1` live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
- Nightly: accept old highs (4 high, 10 medium on 13 Dec), temp cleanup; `test_auth_pg.py` database-name compare; guide pointer test; lesson test `ast.dump`; worktree sessions in `claude_task_usage.py`; by-task-type mode recommendation; watch start-up context size.
- For PR 6 (budget ladder): ChatGPT has one usage meter shared by chat and Codex; the ladder must count that.
- Added 16 Dec and later (detail: `docs/learning/roadmap-additions.md`): efficiency and mutation rules; Dot update contents; follow-up A/B/C items; context tracking, scorecard, idea library, tool catalog, scout pilot; every finding ends in a change or a dated reason.
- Also added: nightly timeouts, zero-coverage alarm, new-commits-only scan, check of the 4 highs; second-model mistake counter; `PYTHONUTF8` logs; Developer Mode (optional); retire the 4, 5 and 6 Dec lessons; PR 4 takes the mutation lesson too.
- Cleanup also: tighten the Codex `deny_read` test so an extra wildcard fails (locked; normal lock approval).
## Open questions and approvals
- Waiting: hook choice A, B or C, and who writes it.
- Nightly of 16 Dec exists: 0 of 356 parts reviewed, tests timed out on all 5 branches.
- 21 Dec vault: roster/core bookmark, five-hour % on `_live/usage.md`, alarms, `autonomy.md`, `fix-rounds.md`; step 4 baseline and rollback evidence, Codex-vs-Claude comparison, MVP items 8 to 18.
