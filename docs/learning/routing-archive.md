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

## Tasks (moved 12 Dec 2026, second pass)

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-09 | T1 pilot closeout and session-plan rule (#35) | docs, small | Claude Sonnet 5.5, effort n/a (planned: Claude Opus low) | raw gate 1 of 1 (Windows 1049, Linux 1074 passed) | 2 | n/a (Claude tokens not measured; T3 builds the count) | 21:01–n/a |
| 2026-12-09 | T2 gate deadlines, review fixes (#36) | host tooling, medium | Claude Sonnet 5.5, effort n/a (planned: Claude Opus high) | raw gate 1 of 1 (Windows 1049, Linux 1074 passed, proposed 40 and 39) | 4 | n/a | n/a |
| 2026-12-09 | T3a trailing-prose fix (`worker_review.py`, proposed test) | review tooling, small | Claude Opus 5.5, medium (planned: same) | n/a (local 34 passed) | 0 | 100,374 (total with cache reads 1,044,105; `claude_task_usage.py`) | 23:56:45–23:58:00 |
| 2026-12-10 | T3c + T3b Claude task tokens and rule changes | tooling + docs, medium | Claude Opus 5.5, medium (planned: same) | n/a (local 1049 + proposed 64 passed) | 0 | 64,480 (total 4,101,179) | 23:58:02–00:05:10 |
| 2026-12-10 | T3 review, fix round 1, full gate (#38) | review fixes, small | Claude Opus 5.5, medium (planned: same) | host gate 1 of 1 (Windows 1049, Linux 1074) | 1 | 28,958 (total 3,193,521) | 00:05:14–00:18:43 |
| 2026-12-10 | Mutation check of 6 proposed tests | test check, medium | Codex gpt-6.2-sol, medium (planned: same) | n/a (33/50 killed; first launch failed on a Git Bash path rewrite, 1 retry) | 0 | 68,232 (Codex) | 18:21–18:29 |
| 2026-12-10 | Mutation fix round, 17 cases | tests, small | Codex gpt-6.2-sol, medium (planned: same) | raw gate 1 of 1 after the locks (Windows 1125/0/41, Linux 1150/0/16; first Windows run interrupted) | 1 | 50,050 (Codex) | 18:29–18:36 |
| 2026-12-10 | Host tools: spec + proposed tests | spec and tests, medium | Codex gpt-6.2-astra, high (planned: same) | n/a (31 fail on the missing feature, 12 pass) | 0 (2 launches stopped early on locked-test conflicts, owner decided option C; then additive receipt keys) | 26,169 + 20,180 + 80,706 (Codex) | 19:02–19:12 |
| 2026-12-10 | Host tools: code | host tooling, medium | Codex gpt-6.2-sol, medium (planned: same) | raw gate 1 of 1 in the gate worktree (GATE PASS win 1125/0/41, linux 1150/0/16) | 0 | 55,486 (Codex) | 19:13–19:19 |
| 2026-12-10 | Host tools: mutation check + fix round | test check, small | Codex gpt-6.2-sol, medium (planned: same) | n/a (37/43 → all real gaps closed) | 1 | 55,206 + 48,028 (Codex) | 19:24–19:34 |
| 2026-12-10 | `/review-gate` skill + PR (d) plan | docs + command, small | Claude Opus 5.5, medium (planned: same) | host gate 1 of 1 (receipt, GATE PASS win 1172, linux 1197) | 0 | 376,658 for the session 18:00–19:58 (total 33,580,092) | 19:40–20:05 |
| 2026-12-10 | Host tools: orchestration, docs lines, DECISIONS | orchestration + docs, medium | Claude Opus 5.5, medium (planned: same) | see rows above | 0 | 115,109 (total 13,763,803; `--session 1b39d9d8`, 18:56–19:35) | 18:56–19:35 |
| 2026-12-10 | Orchestration: briefs, locks, gates, logs | orchestration, medium | Claude Opus 5.5, medium (planned: same) | see the two rows above | 0 | 74,486 (total 7,198,051; `claude_task_usage.py --session 1b39d9d8`, 18:21–18:48) | 18:21–18:48 |

## Reviews (moved 12 Dec 2026, second pass)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-10 | Host tools diff (f679505) | Mistral Large 4, medium, via the worker | 1 low accepted (`--accept-finding` list stored uncapped; bounded by the findings cap and the owner's command) | 1 low (cp1253 print: `console_print` already replaces) | 37,468 | n/a (122.4 s, $0 reported) |
| 2026-12-10 | Skill diff (12e78a6) | Mistral Large 4, medium, via the worker | 1 low accepted (scratch .sh step) | 0 | see `runs/host/12e78a6…/review.json` | n/a |
| 2026-12-10 | Host tools mutation cases (871368b) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 44,647 | n/a (182.6 s, $0 reported) |
| 2026-12-10 | 17 new test cases + 2 findings rows (bfda420) | Mistral Large 4, medium, via the worker | 0 | 1 (medium: "constant vs itself"; it compares with the literal 600, mutation killed; owner agreed) | 18,596 | n/a (30.5 s elapsed, $0 reported) |
| 2026-12-10 | T3 diff, 2 reviews (ad74bdb, 200cf15) | Mistral Large 4, medium, via the worker | 1 medium + 1 low fixed, then CLEAN with 2 low accepted | 0 | 40,422 and 40,819 | n/a (162 s and 164 s elapsed, $0 reported) |
| 2026-12-09 | T1 docs diff, 4 reviews (e72e6b7, 761583d, 87c0e45) | Mistral Large 4 via the worker | 6 low (5 fixed, 1 accepted) | 0 | see `runs/host/<commit>/review.json` | n/a |
| 2026-12-09 | T2 diff, 5 reviews (1d6c933 to 95181dd) | Mistral Large 4 via the worker | 1 medium and 3 low fixed, 2 low left and logged | 2 (locked-test pin, already answered) | see `runs/host/<commit>/review.json` | n/a |

## Capacity log (moved 12 Dec 2026)

- 2026-12-07; usage script (PR A); small; Codex sol; 5h 10 / W 2; 5h 7 / W 1.
- 2026-12-07: Codex sol medium did a script, its tests and its mutation check in 3 runs per feature with no escalation.
- 2026-12-08; pilot part 2 (first logged fit check: Codex 5h 0, W 64 + 10 reserve, fits); medium; Codex astra medium; 5h 20 / W 4; 5h 32 / W 5 (build), 5h 2 / W 0 (fix, sol).
- 2026-12-08; pilot part 3; medium; Codex astra medium; 5h 30 / W 5 (34→74, 69→84 with the reserve: fits, barely).
- 2026-12-10; label error at `/start-session` (Claude Sonnet 5.5): it said `low: Claude, Codex` because Claude's reached monthly spend cap (€100.06 of €100) was read as red, though its plan windows were green (session 30%, weekly 5%); the owner corrected it to `low: Codex`. Fix: PLAN 45, AGENTS 17, `start-session.md` and the Codex start prompt now say that a reached spend cap only blocks paid overflow and never makes a model red alone. Measured: label corrections by the owner at session start.
- 2026-12-10; PR (d) d1 (api service); medium; Claude Opus 5.5 high; plan share of 60–120M ≈ 12–24M / W 2–3; 3.65M total (69k w/o cache reads), session 34→42, W 20→21.
- 2026-12-10; PR (d) d2 (PgRunStore); medium; Claude Opus 5.5 high; corrected after d1: ~5–8M / W ~1–2; 2.5M total (46k), session 42→47, W 21→21.
- 2026-12-10; PR (d) remaining-estimate revision: after d1 "~6 %" (≈40M at the plan's 7M per 1 %), then "~11 %" (same 40M at d1's own 3.6M per 1 %). Cause: the weekly reading is whole percent, so one sub-task's "1 point" is ±1 point of rounding; d1 alone overstated the rate. d1+d2 together: 6.15M for 1 point (20→21) ≈ 6M per 1 % → best estimate ~7 % for d3–d5 + review/gate/fixes; the brake uses 11 % as the cautious high end until a reading of several points exists. Lesson: compute the rate over the whole PR so far, never from one sub-task's 1-point move.
- 2026-12-10; PR (d) d3 (repo lock, spec-free baseline); hard; Claude Opus 5.5 high; estimate session +15–25, W ~2; real: 3.45M total (60k w/o cache reads) by the tool's count at 21:04 (the last messages may not be in the transcript yet); session 47→52, W 21→22.
- 2026-12-10; PR (d) remaining estimate after d3, over d1–d3 (W 20→22 for ≥9.6M ≈ 4.8M per 1 %): d4 + d5 + mutation, review, gate, fixes ≈ 17M ≈ 3.5 % best, 7 % cautious (brake: 22 + 7 + 10 = 39 % < 70 %). The PR as a whole now looks like ~6–9 % of the week against the plan's 9–17 %. Measuring note: `claude_task_usage.py` reads the transcript as written; on 10 Dec it lagged several minutes behind (d4 read 0.64M at a cut-off of 21:10:49), so per-sub-task counts are low and the PR total at the end is the reliable figure.
- 2026-12-10; PR (d) d4 (queue refuses a repo without `AGENTS.md`); easy; Claude Opus 5.5 high; estimate ~2M; real n/a per sub-task (transcript lag, see above); session 52→55, W 22→22.
- 2026-12-10; PR (d) d5 (stack tests, api-test, docs, live demo); medium; Claude Opus 5.5 high; estimate ~5M; real at the PR total (transcript lag).
