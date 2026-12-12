# Routing archive

Older rows moved out of `routing.md` to keep it under its 150-line cap (owner, 10 Dec). Never deleted:
the 5-task cheapest-option review (AGENTS rule 24) reads this file together with `routing.md`.

## Tasks (moved 10 Dec 2026)

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-08 | part 2 build | host script, medium | Codex astra, medium | 1 of 1 | 1 | 73,900; 5h +32 | 01:16:15–01:26:15 |
| 2026-12-08 | part 2 fixes | small fixes, small | Codex sol, medium | 1 of 1 | 0 | 65,263; 5h +2 | 01:33:35–01:35:53 |
| 2026-12-08 | part 3 build | host script, medium | Codex astra, medium | 1 of 1 | 1 | 62,782; 5h +22, W +3 | 01:41:21–01:46:29 |
| 2026-12-08 | part 3 fixes | small fixes, small | Codex sol, medium | 1 of 1 | 0 | 48,372; 5h +2, W +1 | 01:52:18–01:54:26 |
| 2026-12-08 | mutation check, parts 2 and 3 | mutation check, small | Codex sol, medium | n/a | 0 | 44,549; 5h +2 | 02:00:26–02:03:36 |
| 2026-12-08 | close 8 test gaps | tests, small | Codex sol, medium | 1 of 1 | 0 | 79,291; 5h +5, W +1 | 02:03:53–02:07:57 |
| 2026-12-08 | pilot per-task token capture | tooling, small | Codex gpt-6.2-sol, medium | n/a (local 52 passed) | 0 | 34,131; 5h +3, W +1 | 08:50:18–08:53:09 |
| 2026-12-08 | isolate nightly timeout test | tests, small | Codex gpt-6.2-sol, medium | n/a (local 7 passed, 1 skipped) | 0 | 4,442; 5h +1, W +0 | 08:53:09–08:53:48 |
| 2026-12-08 | require non-editing host Vibe review and probe | host fix, small | Codex gpt-6.2-sol, medium | n/a (local 129 passed, 1 skipped) | 1 | 24,578; 5h +5, W +1 | 10:39:56–10:49:30 |
| 2026-12-08 | isolate Codex CLI connector startup | host safety fix, small | Codex gpt-6.2-sol, medium | n/a (local 119 passed, 1 skipped) | 0 | 38,283; 5h +11, W +2 | 11:23:43–11:31:27 |
| 2026-12-08 | verify session tool inventory and nightly baseline | startup verification, small | Codex gpt-6.2-sol, medium | n/a (local 84 passed, 2 skipped) | 0 | 49,425; 5h +1, W +1 | 11:36:07–11:36:53 |
| 2026-12-08 | verify host gate failures and prepare worker probe | gate diagnosis, small | Codex gpt-6.2-sol, medium | 0 of 1 (host Linux 1006 passed, 40 failed, 16 skipped; local proposals 119 passed, 1 skipped) | 0 | 25,837; 5h +2, W +0 | 11:38:19–11:50:51 |
| 2026-12-08 | prepare pinned worker review of 8a24afd | review tooling, small | Codex gpt-6.2-sol, medium | n/a (five mocked outcomes verified) | 0 | 17,554; 5h +2, W +1 | 12:03:10–12:06:51 |
| 2026-12-08 | mutate launcher tests and connect worker review to host receipts | mutation check and review tooling, small | Codex gpt-6.2-sol, medium | n/a (14 mutations killed, 4 receipt scenarios verified) | 0 | 17,253; 5h +3, W +0 | 12:15:05–12:18:55 |
| 2026-12-08 | fix Windows oversized Git diff hang | MCP process cleanup, medium | Codex gpt-6.2-sol, medium | n/a (3 sync tests and direct Linux Git check passed; async suite timed out locally) | 0 | 174,883; W +0 | 12:20:06–13:51:29 |

## Reviews (moved 12 Dec 2026)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-08 | part 2, 38k chars | Mistral Large 4 | 3 (1 medium, 2 low) | 0 | 39,473 | 01:29:50–01:33:00 |
| 2026-12-08 | part 2 fixes | Mistral Large 4 | 1 (medium) | 1 (low) | 27,068 | 01:39:10–01:40:51 |
| 2026-12-08 | part 3 | Mistral Large 4 | 3 (low) | 0 | 32,340 | 01:49:56–01:51:57 |
| 2026-12-08 | part 3 fixes | Mistral Large 4 | 0 (none reported) | 0 | 25,812 | 01:54:32–01:56:10 |
| 2026-12-08 | tests for the 8 gaps | Mistral Large 4 | 0 (none reported) | 0 | 27,834 | 02:08:28–02:10:25 |
| 2026-12-08 | c5c84ac review rerun 1, timed out | n/a | n/a | n/a | n/a | n/a |
| 2026-12-08 | c5c84ac review rerun 2, timed out | mistral-large-4-0, effort n/a | n/a | n/a | 0 | n/a (901.11 s elapsed, $0 reported) |
| 2026-12-08 | 8a24afd worker startup probe, passed | model n/a, Medium requested | n/a | n/a | 10,987 reported total | n/a (10.9 s elapsed, $0.00 reported) |
| 2026-12-08 | 8a24afd worker review, clean | mistral-large-4-0, medium | 0 | 0 | 51,594 reported total | n/a (156.0 s elapsed, $0.00 reported) |
