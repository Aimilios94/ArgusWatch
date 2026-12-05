# Approvals

Each approval question's recommendation, the user's decision and the outcome.
Written by Claude Code. Dot's 5-day review reports the agreement rate and bad yeses
(a yes whose outcome had to be reverted or fixed). Cap: 150 lines.

| Date | Question | Recommended | Decision | Outcome |
|------|----------|-------------|----------|---------|
| 2026-12-05 | c1 Vibe fixes (#2 and #5) | A/A | A/A | Done, gate green on both systems |
| 2026-12-05 | Lock six MCP test files (imports + Kelvin test) | yes | yes | Done |
| 2026-12-05 | c2 after the Codex limit: wait or Claude finishes | (options, no recommendation) | Wait for reset, resume on astra high | Done: resumed 22:55 UTC (by Claude Code on the user's order) |
| 2026-12-05 | Learning PR (items 1–10) | yes | Yes with changes (Stop hook Copy-Item only after PR (c) merges; items 11, 12 added) | Built and reviewed (Vibe: 1 high, 4 medium fixed); items 13, 14 added |
| 2026-12-05 | Finish the learning PR after PR (c) merges (rebase, shared files, Copy-Item, gate, lock 4 tests, push, PR) | yes | yes | Pending (waits for PR (c)) |
| 2026-12-05 | c2 fix round 3 (2-line byte cap on the commit write-back), past the 2-round loop limit | yes | yes: one loop-rule exception | Pending |
