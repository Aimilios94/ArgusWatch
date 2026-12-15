# STATUS
## For me
- Where we are: step 5 PRs 1 to 3 are merged (#61, #62, #64); the approved lock-gate helper exists and its command is installed.
- What's next: PR 4 (backup roles) plus the launcher fixes, in a new session.
- What waits for you: merge the closeout PR; your yes on the coder-template line and diff check (L-20261215-01); on 21 Dec the vault check.
- Costs this week: Claude week 77% (resets Wed 20:00; `tight: Claude`; pause line 92% until the reset, then 85%); Codex 5h 22%, week 3% (new window); Vibe about €5.41 of €255; no paid credits.
- Open risks: quota pause/resume and `/model` picker parity still untested live; the guard hook still blocks the helper's own `--move` argument.
Date: 2026-12-15.
## Done
- #64 step 5 PR 3: `scripts/approved_gate.py` (prepare, approve, bind, execute), regenerated `/review-gate`, 92 locked tests; two fix rounds (a gate edit outside the brief removed; 52 mutation gaps closed); Vibe clean three times; gate PASS on 8ce589e.
- Closeout records, lessons L-20261215-01 and -02, Dot's three accepted suggestions (`dot.md`).
## Branch and PRs
- `chore/records-step5-pr3` (this closeout PR). No code PR open.
## Next: PR 4 (new session)
1. Backup role resolution and trusted-main dispatch (`docs/plans/step5_failover_design.md`, PR 4 row), plus the launcher fixes below.
2. Launcher fixes with realistic-input tests (a real 19 KB summary, the limit and one over): find why a valid 19 KB summary was refused (limit is 64 KiB); a stopped "summary refused" attempt with a clean tree must not block the next task.
3. First real launcher use showed: account-model check passed for `gpt-6.2-sol` on every run; quota pause/resume not exercised, `/model` picker parity unverified.
4. Describe to the owner first, as a separate item: a gate-side check for a base or head change after the helper launches the gate.
## Cleanup list (in order)
- Guard hook blocks the helper's `--move` argument naming the locked folder (known false positive; also "Vibe" inside text, file-tool exception for the command files). TOP.
- Alarms are never dropped (`scripts/harvest_check.py`; `alarms.md` is at its cap). Nightly: HIGH, a missing report must raise an alarm (the 15 Dec run was missed: PC off at 02:00, `StartWhenAvailable` off, battery block on; task settings are the owner's install).
- "PR trends count merged PRs" (first full-gate result and owner minutes per merged PR). Install rehearsals show the real root's digest, or say it will differ.
- Coder template line and builder diff check for out-of-scope gate, review or hook files (L-20261215-01, needs the owner's yes).
- Known-limit regression check: start with one repeatedly missed boundary (the limit and one over), then compare 3 to 5 runs.
- Codex container `init: true`; hostile-task fence test reads logs as UTF-8; gate checks its tools first; lock updates lesson evidence paths; `learning_review.py` cp1253 print; `codex_image.ps1` live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
- Nightly: accept old highs (4 high, 10 medium on the 13 Dec report), record highs and mediums, temp cleanup; `test_auth_pg.py` database-name compare; guide pointer test; lesson test `ast.dump`; vault script; worktree sessions in `claude_task_usage.py`. Step 7 additions: by-task-type mode recommendation. Harvest: watch start-up context size (5.1k to 7.2k). Deferred: PR trends; a retirement helper for `shared_core/`.
## Open questions and approvals
- For PR 6 (budget ladder): ChatGPT now has one usage meter shared by chat and Codex, so Dot's chats draw on Codex's budget; the ladder must count that. Codex on 15 Dec: 5h 78% left, week 97% left (just reset).
- 21 Dec vault: roster/core bookmark, five-hour % on `_live/usage.md`, applied-lessons page, bookmarks for alarms, `autonomy.md`, `fix-rounds.md`. Also due: step 4 five-day baseline and rollback evidence, the Codex-vs-Claude comparison, MVP items 8 to 18.
- Waiting: merge of the closeout PR.
