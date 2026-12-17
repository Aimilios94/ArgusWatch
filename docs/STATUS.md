# STATUS
## For me
- Where we are: #70 merged; building hook PR "B" (three fixes only, no variable tracking); old hook still installed.
- What's next: B, then the session-ID fix, then C (protection at OS or container level, design first), then dashboard A.
- What waits for you: nothing until B's checks pass; on 21 Dec the vault check.
- Costs this week: Codex week 35% (15:17 UTC 17 Dec); Claude week 2% at the last reading; no paid credits.
- Open risks: the known hook limits below.
Date: 2026-12-17.
## Dot: relay this
Gate PR #70 is merged. Hook round 4 was dropped as unsafe; the owner chose B, which is being built now. Builder session ID 022d2146-b6cf-4f0e-a51d-f45711dec78f (claude-sonnet-5-5).
## Known limits of the hook (review 24 Dec)
- Writes through a shell variable or working directory are not caught: the 20 commands from Astra's check (summary in `runs/task-launcher/df8d9e710acd40188d714eb79790f4f8/`).
- Spellings `checks/./locked` and `docs/../.claude` are not caught (Vibe, 16 Dec).
## Done
- #70: docs-only gate scope, roadmap format test, Vibe review reuse for lock commits; commands installed. Gate PASS on e717c8a (Windows 1999, Linux 2031).
- Hook round 4 (`feat/guard-hook-fix`, local only): mutation 77.8% (builder), 82.2% (Astra); not used.
## Next
1. B on `feat/guard-three-fixes`: Sol, tests, corpus, mutation, Vibe, Astra; then lock prepare, gate and install at the PC.
2. Session ID in `runs/session/current.json` (start-session, Dot read list, vault Now box, closeout check, relay count), plus the launcher's locked-test check; you install the commands.
3. C: design for read-only `checks/locked`, `.claude`, `.vibe`; no code before your approval.
4. Dashboard follow-ups A, B, C; step 5 PR 4 (backup roles).
## Branch and PRs
- Records on `chore/records-2026-12-16c` (local, no PR yet).
## Cleanup list
- In `docs/learning/roadmap-additions.md` (moved there 17 Dec).
## Open questions
- Nightly of 16 Dec: 0 of 356 parts reviewed, tests timed out on all 5 branches.
- 21 Dec vault: roster/core bookmark, five-hour % on `_live/usage.md`, alarms, `autonomy.md`, `fix-rounds.md`, MVP items 8 to 18.
