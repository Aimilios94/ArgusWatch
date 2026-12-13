# STATUS
## For me
- Where we are: step 5 design done and accepted (owner, 13 Dec): 8 PRs. It is committed on `chore/step5-design`, local only.
- What's next: PR 1 in a new session.
- What waits for you: say whether to push the design branch as a docs PR; per PR one approval, then your merge; on 21 Dec the vault check.
- Costs this week: Claude week 67% at 18:45 UTC (resets Wed 20:00; `tight: Claude`; pause at 85%); Codex 39% of 5h left (resets 21:10 UTC), 66% of week; Vibe €5.00 of €255, API €0.02; no paid credits used.
- Open risks: the guard still refuses the builder's locked-test gate command; the launcher lacks three compose dummies (set by hand).
Date: 2026-12-13.
## Done
- #54 to #59 merged: step 4, the autonomy and fix-round rules, the 13 Dec closeout.
- Step 5 design by Codex (design model: GPT-6.3 Astra via the VS Code extension, gpt-6.2-astra high via the container CLI, which is pinned to 0.174.0 and does not offer 6.3).
## Handoff: step 5
- Design: `docs/plans/step5_failover_design.md` (brief beside it); review clean on a3e6fee. PR branches come from `github/master`, which lacks the design until the docs PR merges (read it with `git show chore/step5-design:<path>`). That PR needs a review and the full host gate.
- Owner rules for step 5 (they override the design's owner-step column):
  - One approval per PR listing lock moves and push/PR, with the rehearsal results in that question; then the owner merges.
  - Claude or Codex runs the rehearsals (PRs 2 to 7). The owner only rebuilds (PR 1), installs commands (PRs 3 and 7) and gets Dot's confirmation (PR 7).
  - If PR 2 or 6 passes 170k assembled characters, split it without asking and say so in one line.
- PRs (estimated k of the 200k review limit):
  1. Codex CLI pin update (0.177.4 is newest; 6.3 unverified, revert by image tag), extension off on Windows, rule 11 wording, clone placeholder check; 114-140. `scripts/codex_image.ps1` refuses while the `arguswatch-codex:pre-checks` tag exists: handle it without losing the way back.
  2. Launcher: model-list check, timeout, log, recovery, summary check; 147-169.
  3. Lock-gate helper and command; 112-141.
  4. Backup roles and host operations; 126-154.
  5. Backup reviewers; 125-155.
  6. Ladder, reset-aware rule, notices, fix rounds, report-only; 147-169.
  7. Activation: rule 17, PLAN 45 and 55; 127-167.
  8. Records only; 107-132.
- PR 1 models: code `gpt-6.2-sol` medium; review Mistral Large 4; Claude Sonnet 5.5 medium gates.
## Pending records rows
For a records PR; archive `docs/learning/routing.md` first (at 140 lines). Run folder: `runs/2026-12-13T1900_step5-design/`.
- routing: `gpt-6.3-astra` refused, 0 tokens, 18:52:11-18:52:14. Design `gpt-6.2-astra` high (planned 6.3), 101,262, 18:54:11-19:00:08, 5h left 71 to 42%, week 71 to 67. Revision `gpt-6.2-sol` medium, 67,515, 19:22:39-19:26:18, 5h 42 to 39, week 67 to 66; started 108 min before reset, usual cost unknown. Fix rounds 0.
- reviews: Mistral Large 4 medium, 25,678 tokens 15 s and 27,604 tokens 21 s, 0 findings, cost reported 0.0.
- Claude builder, Sonnet 5.5 medium: 120,489 tokens without cache reads, 4,937,290 total, 18:50:55-19:29:37.
- approvals: design start (yes); swap to 6.2 astra (yes); nine suggestions (accepted, one changed); 8-PR list with combined approvals (yes).
- autonomy, done alone: branch, local commits, two reviews, connector check, replacing and restoring the clone's copy of the design. Asked: design start, model swap. Owner minutes: ask.
- findings: the container CLI lacks 6.3; the backup image tag blocks a rebuild; the guard hook blocks an inline script that only names the reviewer.
- also: `docs/learning/expertise/codex.md` review; DECISIONS rows for the design answers (show the owner first).
## Next
1. Step 5 PR 1.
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
