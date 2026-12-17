# STATUS
## For me
- Where we are: #70 merged; hook PR "B" (three fixes) is built and stopped at my mutation check (86.7%, line is 90%); old hook still installed.
- What's next: your choice on B, then the session-ID fix, then C (protection at OS or container level, design first), then dashboard A.
- What waits for you: the B choice; merge of the records PR; on 21 Dec the vault check.
- Costs this week: Codex week 35% (15:17 UTC 17 Dec, before two Sol runs); Claude week 2% at the last reading; no paid credits.
- Open risks: the known hook limits below.
Date: 2026-12-17.
## Dot: relay this
Hook PR B is built (branch `feat/guard-three-fixes`, 2c80543, local). Vibe clean, tests pass, but the builder's mutation check killed 234 of 270 (86.7%), under 90%. Choose: A (recommended) one round adding tests only, hook unchanged; B drop the PR and go straight to C. Builder session ID 022d2146-b6cf-4f0e-a51d-f45711dec78f (claude-sonnet-5-5).
## Known limits of the hook (review 24 Dec)
- Writes through a shell variable or working directory are not caught: the 20 commands from Astra's check (summary in `runs/task-launcher/df8d9e710acd40188d714eb79790f4f8/`).
- Spellings `checks/./locked` and `docs/../.claude` are not caught (Vibe, 16 Dec).
- `vibe config ...` needs no `--worktree` (Vibe, 17 Dec).
## Done
- #70: docs-only gate scope, roadmap format test, Vibe review reuse for lock commits; commands installed. Gate PASS on e717c8a (Windows 1999, Linux 2031).
- Hook round 4 (`feat/guard-hook-fix`, local only): dropped as unsafe.
## Next
1. B: your choice; then Astra check, lock prepare, gate and install at the PC. Fix 3 only tightens: the changed locked assertions go from "allowed" to "refused".
2. Session ID in `runs/session/current.json` (start-session, Dot read list, vault Now box, closeout check, relay count), plus the launcher's locked-test check; you install the commands.
3. C: design for read-only `checks/locked`, `.claude`, `.vibe`; no code before your approval.
4. Dashboard follow-ups A, B, C; step 5 PR 4 (backup roles).
## Cleanup list
- In `docs/learning/roadmap-additions.md` (moved there 17 Dec).
## Open questions
- Nightly of 16 Dec: 0 of 356 parts reviewed, tests timed out on all 5 branches.
- 21 Dec vault: roster/core bookmark, five-hour % on `_live/usage.md`, alarms, `autonomy.md`, `fix-rounds.md`, MVP items 8 to 18.
