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

## Tasks (moved 12 Dec 2026, third pass)

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-10 | PR (d) d1–d5 + review and mutation fixes (Claude-only baseline, MVP item 7) | backend + compose, large (d3 hard) | Claude Opus 5.5, high (planned: same) | host gate 1 of 1 (Windows 1172, Linux 1197) | 2 (review lows, mutation gaps) | 42.2M total, 0.39M w/o cache reads (20:28–21:50); session 34→75 %, W 20→25 % | 20:28–21:50 |
| 2026-12-10 | PR (d) mutation check | tests, medium | Codex gpt-6.2-sol, medium (planned: same) | n/a | 0 (Claude fixed the 15 gaps) | 34,786 + 61,957 | 21:28–21:31, 21:31–21:38 |

## Reviews (moved 12 Dec 2026, third pass)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-10 | PR (d) d1–d5 (68d058b) | Mistral Large 4, medium, via the worker | 4 low, all fixed in fix round 1 (2 fixture writes without `newline`, 1 constant-vs-itself assert, 1 real fail-open edge in `hold()`: a work that swallows the stop returned success; new test fails on the old code) | 0 | 63,105 | n/a (174.2 s elapsed, $0 reported) |
| 2026-12-10 | PR (d) final head with the mutation tests (5341767) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | see `runs/host/5341767…/review.json` | n/a ($0 reported) |

## Capacity log (moved 12 Dec 2026, third pass)

- 2026-12-10; PR (d) total; Claude Opus 5.5 high; plan 9–17 % of the week (60–120M), revised after d3 to 3.5 % best / 7 % cautious for the rest; real: W 20→25 % (5 points) for 42.2M total, session 34→75 %. The plan was high by about 2x; the revised high end was right, the best estimate low (review, mutation and fix rounds cost more than d1–d4 suggested).

## Weekly threshold (moved 12 Dec 2026, third pass)

- 2026-12-07: Mistral (Vibe) is about 1% used (€1.62 of €255 this month): candidate for more Vibe reviews later.

## Orchestrator pilot (moved 12 Dec 2026, third pass)

- 2026-12-07; Claude (building the pilot); no PR yet; Linux gate pass, Windows tests pass; 2 fix rounds; about €5 and Codex 0.25M; user: 2 chat screen tests, 1 lock approval.
- 2026-12-08; Claude (building the pilot); PR from chore/codex-orchestrator; host gate Linux pass, full gate red only for approved locks; 3 fix rounds; about €6.63 and Codex 0.37M; user: 1 approval, balance screenshots.
Note 2026-12-09: `worker_review.py` lives only in the Codex clone's `runs/host/`; moving it into the repo belongs with T2 or later.

## Pilot part cap (moved 12 Dec 2026, third pass)

- plan draft; Codex 52k; 250k.
- chat test (two turns); Codex about 14k; 250k.
- part 1 session_host (astra high build, sol medium 2 fix rounds and mutation); Codex 179k, Vibe 2 reviews (tokens not reported); 250k.
- 2026-12-07 capacity: part 1; Codex 5h estimate 15 points after 59%; real 4 (63%).
- parts 2 and 3 together (mutation check and test fixes covered both): Codex 374k + Vibe 153k = 527k; cap 500k (2 × 250k), about 5% over, from the 8 test gaps.
- 47b per-task token capture and timeout-test isolation, separately: Codex 34,131 and 4,442 of 250,000 each. Vibe pending. Fit estimate per small part 5h +7 / W +1, with 10-point reserve; actual +3 / +1 and +1 / +0.
- 2026-12-08: astra medium built both host scripts with 1 gate pass each; sol medium did every fix and test round; no astra high needed.
Planned vs actual (AGENTS rule 25), 2026-12-09: the plan said Claude Opus for T1 and T2; the session ran on Claude Sonnet 5.5 (effort not reported). No `/model` switch was confirmed. Mismatch logged; both tasks passed their gates, so Sonnet is a candidate for docs and tooling tasks of this size.
Mistral spend this session: €1.96 → €2.16 of €255 for about 9 reviews (about €0.02 each).
- 2026-12-11 21:32–22:11 UTC, Git base migration (large, gate-critical tooling and test replacements). Planned Codex GPT-6.2 Astra high throughout per owner. Actual Codex, runtime model/effort and tokens n/a from this session surface. One mutation fix round (20/21 → 21/21). Builder Vibe review and full gate pending. Owner reported GPT-6.2 Astra high exhausted the 5-hour window during this task. Exact start/end percentages and token counts n/a. Gate-critical design stays on Astra. Mechanical steps go to Sol medium based on usage pace. Measure 5-hour-window percentage used per task by model and effort at `/end-session`.

## Tasks (moved 13 Dec 2026)

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-12 | Step 4 design, shared core + applied lessons (2bd8181) | design, large | Codex GPT-6.3 Astra, high (planned: GPT-6.2 Astra, high) | n/a (design only) | 0 | 5h window left 95 % → 87 % (owner); tokens n/a | n/a–17:41 (commit time) |
| 2026-12-12 | Step 4 design revision (cbbce7b) | design fix, medium | Codex GPT-6.3 Astra, high | n/a (design only) | 1 | 5h window left 86 % → 73 % (owner); tokens n/a | n/a |
| 2026-12-12 | Step 4 design edit, six fixes (0028f85) | design fix, small | Codex GPT-6.2 Sol, medium (planned: same) | n/a (docs only, no tests run) | 2 | 5h window left 73 % → 67 % (owner); tokens n/a | n/a |
| 2026-12-12 | Step 4 phase 4a.1, core sources and roster validator (df6a7bf): PASS | source extraction, medium | Codex GPT-6.2 Sol, medium (planned: same) | n/a (no gate; container 18 passed, Ruff, 7/7 mutations; host rerun 18 passed, Ruff) | 0 | 5h window left 59 % at the end (owner); Codex's own reading 66 % → 60 %, 75,861 tokens | 18:45–18:56 |
| 2026-12-12 | Step 4 phase 4a.2, indexed generation and Dot checklist (a454c60): FAIL at builder verification (Codex reported PASS) | implementation and fixtures, medium | Codex GPT-6.2 Sol, medium (planned: same) | 0 of 1 (Linux-only gate: 1261 passed, 1 locked failed, 2 Ruff I001; proposed 48 passed; Codex container 51 passed, 6/6 mutations) | 1 (inside the run); gate fix round in the next row | 5h window left 57% → 46% (owner); Codex's reading at verification 48%, 89,408 tokens | 19:18–19:31 |
| 2026-12-12 | Step 4 phase 4a.2 fix round 1 (98ab12b): PASS | fix, small | Codex GPT-6.2 Sol, medium (planned: same) | 1 of 1 (Linux-only gate: 1262 passed, Ruff ok; proposed 48 passed; Codex container 59 passed; reported 3 files +6 −2, actual 5 files +67 −65) | 1 | 5h window 45% at the start (owner), no closing reading; tokens n/a | n/a |
| 2026-12-12 | Step 4 phase 4a.3, delivery and migration (1b17a24): FAIL at builder verification | implementation, large | Codex GPT-6.2 Sol, medium (planned: same) | 0 of 1 (Linux-only gate 1262 passed, newline check 1: `scripts/build_prompt.py:172`, an older line; proposed win 54/0/1, linux 53/0/2; rehearsal all steps ok) | 1 (inside the run); gate fix pending | 43% five-hour left at start (owner, 20:25); unknown at end | 20:25–20:39. Rule-11 deviation: by its own account Ruff ran with a cached Windows executable, which the container cannot run; no other trace. Its PowerShell cases were skipped in the container, not run |
| 2026-12-12 | Step 4 phase 4a.3 gate fix: `newline=` in `scripts/build_prompt.py` (builder-authored, author model: Claude) | fix, tiny | Claude Sonnet 5.5, medium | 1 of 1 (755ab60, Linux-only gate: 1262 passed; newline, Ruff, scope, locked ok) | 1 | n/a | n/a |
| 2026-12-12 | Step 4 phase 4a.4, trusted gate integration (6a5be3b): FAIL at builder verification | implementation, large | Codex GPT-6.2 Sol, medium (planned: same) | 0 of 1 (Linux-only gate: 1262 passed, Ruff 5 errors and 4 unformatted files; proposed win 90/0/1, linux 89/0/2; 30 % budget rule missing from PLAN) | 1 (inside the run); gate fix pending | 33% five-hour left at start (owner, 21:01); no closing reading; tokens n/a | 21:01–21:16 |
| 2026-12-12 | Step 4 phase 4a.4 fix: Ruff, PLAN 55's 30 % line, repeated `dot.md` lines (builder-authored, author model: Claude) | fix, small | Claude Sonnet 5.5, medium | 1 of 1 (724b746, Linux-only gate: 1262 passed, Ruff, newline, scope, locked ok; proposed win 90/0/1, linux 89/0/2) | 1 | n/a | n/a |
| 2026-12-12 | Step 4 phase 4a.5, evidence size boundary and mutation consolidation | test and verification, small | Codex GPT-6.2 Sol, medium (planned: same) | n/a (container 91 passed, 2 skipped, 3/3 mutations, 10 tracked outputs current, 3 owner-pending copies) | 0 | 5h window left 91% at 22:14 (owner), closing reading and tokens n/a | 22:17–22:19 |
| 2026-12-12 | Step 4 phase 4a.5 fix: shared-core counts line in the `/end-session` source (builder-authored, author model: Claude) | fix, tiny | Claude Sonnet 5.5, medium | 1 of 1 (ed120bf, Linux-only gate: 1262 passed, only the expected CORE OWNER PENDING; proposed win 92/0/1, linux 91/0/2; install rehearsal passed). Lock: full gate on 94de084 FAILED (test_migration fixture, 2 linux, 4 win); fixture fix builder-authored | 1 | n/a | n/a |

## Reviews (moved 13 Dec 2026)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-12 | Step 4 brief + design (2bd8181) | Mistral Large 4, medium, via the worker | 1 medium (design saved in `docs/design/`, brief says `docs/plans/`); open, owner to decide | 0 | 34,283 | n/a (83.66 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 revised design (cbbce7b) | Mistral Large 4, medium, via the worker | 1 medium (header vs the 3,500-character pilot cap), 2 low (brief's budget line, brief's design model); first try timed out at 300 s, 1 retry | 0 | 42,075 | n/a (93.94 s elapsed for the retry, $0 reported) |

## Reviews (moved 13 Dec 2026, second pass)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-12 | Step 4 design edit (0028f85) | Mistral Large 4, medium, via the worker | CLEAN; 2 low (reviewer `effort = "script"` wording; budget rule not in `docs/PLAN.md`), open | 0 | 41,469 | n/a (39.75 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.1 (df6a7bf) | Mistral Large 4, medium, via the worker | 1 medium (design §11 still says 60 %; the brief's 30 % replaces it), 2 low (budget lines under the capacity log; AGENTS not updated until the cutover); open | 0 | 88,969 | n/a (251.16 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.2 (a454c60) | Mistral Large 4, medium, via the worker | NOT RUN: branch diff 230,878 bytes is over the 200,000 review cap; owner to decide | n/a | 0 | n/a |
| 2026-12-12 | Step 4 plan documents (da77c43) | Mistral Large 4, medium, via the worker | 1 low (brief's stale 60 % clause) | 2 (medium: length unit; low: the two baselines) | 43,247 | n/a (40.38 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 plan documents, wording fixes (565342e) | Mistral Large 4, medium, via the worker | 1 low (30 % rule before the PLAN update), 1 low already agreed (reviewer `effort`) | 1 medium (design:272, Windows run ignored) | 47,194 | n/a (75.8 s elapsed, $0 reported) |

## Reviews (moved 13 Dec 2026, third pass)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-12 | Step 4a part1 (eb2d99f, #49) | Mistral Large 4, medium, via the worker | CLEAN; 1 low (the obsolete-file check skips the repo root and non-Markdown files; for 4a.4) | 1 low (`test_no_escape` skipped on Windows; Linux runs it) | 75,777 | n/a (210.64 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.3 (1b17a24) | Mistral Large 4, medium, via the worker | CLEAN; 1 low (two items numbered 13 in `expertise/reviewer.md`) | 1 low (PowerShell cases skip on Linux; the full gate's Windows half runs them) | 51,935 | n/a (182.61 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.3 gate fix (755ab60) | Mistral Large 4, medium, via the worker | 1 low (two items numbered 13 in the reviewer guide) | 1 low (`session_host.py:251` guard) | 59,917 | n/a (144.8 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.4 (6a5be3b) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it did not catch the missing PLAN budget rule) | 0 | 78,762 | n/a (227.06 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.5 (33ab2bf) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it did not catch the missing closeout counts) | 0 | 19,504 | n/a (49.78 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.5 closeout line (ed120bf) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 20,549 | n/a (30.67 s elapsed, $0 reported) |

## Reviews (moved 13 Dec 2026, fourth pass)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-12 | #47 (e36aef3, then bd2b95d) | Mistral Large 4, medium, via the worker | CLEAN; 2 low on bd2b95d (one is the resume-skips-base-refresh, cleanup list) | 0 | 53,673 and 60,922 | n/a (123.73 s and 209.64 s) |
| 2026-12-12 | Step 4 phase 4a.5 lock (94de084) | Mistral Large 4, medium, via the worker | 1 low (design wording) | 0 | 29,404 | n/a (91.03 s) |
| 2026-12-12 | Step 4 part3 PR head (c5fae71), #52 | Mistral Large 4, medium, via the worker | 1 low (stale `git mv -f` rows, fix in 4b) | 0 | 28,569 | n/a (73.14 s); host full gate PASS win 1327/0/44, linux 1353/0/18, CORE PASS |
| 2026-12-12 | Step 4 phase 4a.4 fix (724b746) | Mistral Large 4, medium, via the worker | 2 low (an OSError from `core_events.record` only warns: `gate.py:511`, `generate_core.py:173`; open) | 0 | 82,009 | n/a (168.56 s elapsed, $0 reported) |
| 2026-12-12 | Archive PR #50 (0b7d911) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 20,896 | n/a (18.39 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 part2 PR head (cbb6f32), attempts 1 and 2: TIMED OUT at 300 s | Mistral Large 4, medium, via the worker | n/a | n/a | n/a | n/a (about 300 s each; second 300.59 s; prompt 174,921 characters) |
| 2026-12-12 | Step 4 part2 PR head (cbb6f32), attempt 3: CLEAN, PR #51 | Mistral Large 4, medium, via the worker | 3 low (no test at the 8,192-byte evidence cap, `core_gate.py:103`; the two event-write warnings, `gate.py:511` and `generate_core.py:173`, planned as a 4b alarm); open | 0 | 83,175 | n/a (227.81 s elapsed, $0 reported; prompt 174,921 characters) |
| 2026-12-12 | #53 closeout (f82b0b6) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 30,179 | n/a (42.98 s) |

- 2026-12-12; budget rule change (owner): Astra high needs at least 60 % of the Codex 5h window left (was 90 %). Reason: the step 4 design run used 8 %, the revision 13 %.
- 2026-12-12; budget rule change (owner), replaces the line above: every Codex run starts a job only with at least 30 % of the 5h window left, otherwise it stops and asks; holds until step 5 replaces it.
- 2026-12-12 16:11–16:11 UTC, mechanical finish (small), Codex GPT-6.2 Sol (`gpt-6.2-sol`), medium per owner. Added the vault handoff and finalized the commit. Tokens and usage delta n/a. No additional fix rounds or formal gates. Prior container suite and mutation results carried forward.
- 2026-12-12 18:45–18:56 UTC, shared core 4a.1 (medium, source extraction and validator), Codex GPT-6.2 Sol medium planned and observed. Phase commit contains this row, started at `56975cb`. Container checks passed, 18 tests and 7/7 mutations, one retry after formatting the descriptor arrays. Host gate and Vibe review pending. At verification the session had recorded 75,861 uncached-input plus output tokens and the 5-hour window went from 66% to 60% left.
- 2026-12-12, 4a.2 deviation: the Codex container's offline cache had no Linux Ruff wheel, so Codex ran Ruff on the Windows host (its code had no review yet). The builder's verification ran the branch code only in the gate's Linux-only container.
- 2026-12-12 20:25–20:39 UTC, shared core 4a.3 (large, delivery and migration), Codex GPT-6.2 Sol medium per the session assignment. One fix round, 214 container tests passed, 3 skipped, 5/5 mutations killed, no formal gate or Vibe review. Owner reported 43% five-hour and 91% weekly remaining at start. Ending usage and tokens n/a. Builder review and Windows rehearsal pending.
- 2026-12-12 21:01–21:16 UTC, shared core 4a.4 (large, trusted gate integration), Codex GPT-6.2 Sol medium planned and actual. 36 phase and 3 legacy assertion checks, one verification fix round, 6/6 mutations, no formal gate or Vibe review. Owner read 33% five-hour and 90% weekly remaining at start, ending usage and tokens n/a.
- 2026-12-13, shared core 4b.1 (large, lesson validation and command delivery), Codex GPT-6.2 Sol medium per the approved assignment. Codex container checks passed with two platform skips, and 21/21 mutations were killed. Host gate, independent review and lock pending. Relaunched run 12:42:07-12:57:37 UTC, 177,285 tokens, Codex 5h 16% -> 30% used. Owner reported 89% five-hour and 85% weekly remaining at 12:21 UTC.
- 2026-12-13 12:29–12:35 UTC, step 4b.1, Codex GPT-6.2 Sol medium: interrupted: power loss. About 6 minutes of run lost, about 11 counting the restart (to 12:40). Last saved test run 31 passed, 2 failed; no report, mutation score or tokens. Codex 5h 11% → 16% used.
- 2026-12-13, review of the trimmed 4b head e999f35: Vibe mistral-large-4-0 medium, CLEAN, 2 low, both false positives (1 on the fix-rounds guard by builder reading; 1 about a missing Date cell, probed later: false positive), 81,326 tokens, reported cost 0, 226 s, prompt diff 174,925 characters.
- 2026-12-13 15:47 UTC, start log (reset-aware rule): guide rename fix round 1, Codex GPT-6.2 Sol medium, 27% of the 5-hour window left, 3 min to reset, usual cost about 6%.
- 2026-12-13 15:37–15:41 UTC, guide rename (small, rename, test and git setting), Codex GPT-6.2 Sol medium planned and actual, 80,198 tokens, 5h 67% -> 73% used, one fix round follows (pointer test).
- 2026-12-13 15:46–15:47 UTC, guide rename fix round 1 (small, one test), Codex GPT-6.2 Sol medium planned and actual, 15,260 tokens, 5h 73% -> 74%, 6/6 mutations.
- 2026-12-13, review of guide rename head b603b1c: Vibe mistral-large-4-0 medium, CLEAN, no findings, 149 s, prompt 83,087 characters.

## Rows moved 13 Dec 2026 (step 5 closeout)

Task rows:

| 2026-12-12 | Step 4a builder session (#48 to #52), closeout | orchestration, large | Claude Sonnet 5.5 medium (planned: same) | 4 red host gates, expected ones left out | 5 | 1.21M tokens without cache reads, 52.1M total (transcript) | 17:15–23:10 |
| 2026-12-12 | Label until Wed 16 Dec: `tight: Claude` (owner): builder stays on Sonnet medium, work moves to Codex where possible | capacity | n/a | n/a | n/a | Claude week 50% on day 4 | 23:30 |

Review size and time rows:

| 2026-12-12 | #48, da77c43 | 96,091 | 40.38 | 43,247 |
| 2026-12-12 | #48, 565342e | 96,072 | 75.8 | 47,194 |
| 2026-12-12 | #49, eb2d99f (over the 150,000 warning level) | 155,694 | 210.64 | 75,777 |
| 2026-12-12 | part2, 1b17a24 (4a.3 only) | 84,275 | 182.61 | 51,935 |
| 2026-12-12 | part2, 755ab60 | 104,365 | 144.8 | 59,917 |
| 2026-12-12 | part2, 6a5be3b (over the 150,000 warning level) | 156,134 | 227.06 | 78,762 |
| 2026-12-12 | part2, 724b746 (prompt 199,425 of 200,000 characters) | 198,004 | 168.56 | 82,009 |
| 2026-12-12 | archive #50, 0b7d911 (prompt 33,196 characters) | 31,710 | 18.39 | 20,896 |
| 2026-12-12 | part2 #51, cbb6f32, timed out twice (prompt 174,921 characters) | 173,487 | >300 | n/a |
| 2026-12-12 | part2 #51, cbb6f32, retry (prompt 174,921 characters) | 173,487 | 227.81 | 83,175 |

## Tasks (moved 16 Dec 2026)

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-13 | Offline pytest and Ruff in the Codex container; author model: Codex (GPT-6.2 Sol medium) | implementation and tests, medium | Codex GPT-6.2 Sol, medium (planned: same) | n/a (pre-review). pytest in container: yes, from a leftover copy under `runs/` of the 4a.2 run, not the image (165 passed, 2 skipped, 4 deselected). Ruff in container: no (unavailable). Launch: hand-typed `codex exec` by the builder, 45-min limit; blocked commands: none | 0 | 115,253 | 10:48:52–10:55:48 |
| 2026-12-13 | #53 review row (carried over): see Reviews | review | Mistral Large 4, medium | full gate PASS win 1327/0/44, linux 1353/0/18, CORE PASS | 0 | 30,179 | n/a |
| 2026-12-13 | Container checks mutation run (aeb3c47) | mutation check and proposed-test fix, small | Codex GPT-6.2 Sol, medium (planned: same) | n/a. Codex container pytest 5 passed, 2 skipped, 4 deselected. Mutations 19/24 before and 24/24 after, with one equivalent excluded. Ruff unavailable. Launch: hand-typed, blocked commands: none | 1 | 90,984 | 11:06:40–11:12:30 |
| 2026-12-13 | Container checks fix: `codex_image.ps1` default root (builder-authored, author model: Claude) | fix, tiny | Claude Sonnet 5.5, medium | review CLEAN, Linux-only gate 1353/0/18; rebuild by the owner (local 80663c4734a8, pre-checks e893f380ceab), live tests 13 passed; leftover pytest copy deleted from the Codex clone | 1 | n/a | n/a |
| 2026-12-13 | Container live tests: skip fixture with `ARGUS_REQUIRE_LIVE` (builder-authored, author model: Claude) | test fix, tiny | Claude Sonnet 5.5, medium | four cases shown before the lock | 1 | n/a | n/a |
| 2026-12-13 | Container checks: full gate on 213b8e9 FAILED (routing.md at 152 lines, log cap 150); rows archived | log fix, tiny | Claude Sonnet 5.5, medium | 0 of 1 (win 1335/1/44, linux 1357/1/22, CORE PASS) | 1 | n/a | n/a |
| 2026-12-13 | Container checks: full gate on aba239a, PR #54 (merged, 735f8eb) | gate, small | Claude Sonnet 5.5, medium | 1 of 2 (first FAIL: builder typo in the scratch scope list, tests passed; then PASS win 1336/0/44, linux 1358/0/22, CORE PASS) | 0 | n/a | n/a |
| 2026-12-13 | 4b.1 duty fix: learning-log exclusion rule and power-loss lesson tags (builder-authored, author model: Claude Sonnet 5.5) | docs and rule fix, small | Claude Sonnet 5.5 medium | pre-review; regenerated without a model run | 1 | n/a | n/a |
| 2026-12-13 | 4b.1 fix round 1: mutation score needs killed plus accepted to equal total | fix, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 126 passed, 2 skipped; 9/9 mutations killed | 1 | 31,797; 5h 30% -> 32% | 13:18:30–13:21:25 |

## Reviews (moved 16 Dec 2026)

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-13 | Codex container checks (aeb3c47) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it missed the empty `$PSScriptRoot` default that stops `codex_image.ps1` without `-Root`) | 0 | 60,373 | n/a (188.45 s elapsed, $0 reported) |
| 2026-12-13 | Codex container checks, script fix (3201b15) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 58,364 | n/a (97.56 s elapsed, $0 reported) |
| 2026-12-13 | Codex container checks, locked head (213b8e9) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it did not catch the log cap) | 0 | 60,586 | n/a (106.06 s elapsed, $0 reported) |
| 2026-12-13 | Codex container checks, PR head (aba239a, #54) | Mistral Large 4, medium, via the worker | 0 high or medium; 2 low (owner-command test needs a PowerShell that runs scripts: intended) | 1 low (compose guard: the older `test_codex_static.py` pins mounts and privileges) | 74,658 | n/a (214.59 s elapsed, $0 reported) |
| 2026-12-13 | 4b.1 (fcf47f4), attempt 1: INTERRUPTED, no verdict | Mistral Large 4, medium, via the worker | n/a | n/a | 139,732 | 195.17 s |
| 2026-12-13 | 4b.1 (fcf47f4), attempt 2: INTERRUPTED, no verdict | Mistral Large 4, medium, via the worker | n/a | n/a | 124,907 | 104.11 s |
| 2026-12-13 | 4b.1 (08e8952), attempt 3 | Mistral Large 4, medium, via the worker | NOT CLEAN: 1 medium (mutation score check accepts survivors), 1 low (Python 3.12 dump strings, already listed) | 0 | 78,123 | 245.42 s |
| 2026-12-13 | 4b.1 fix (6c4b1e8): CLEAN | Mistral Large 4, medium, via the worker | 2 low (Python 3.12 dump strings; an unchanged applied lesson is not re-verified) | 0 | 71,764 | 183.72 s |

## Tasks, moved 17 Dec

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-13 | Step 4b.2: harvest, alarms, gate lesson enforcement, evidence re-verification | implementation and tests, large | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 503 passed, 3 skipped; 46/46 mutations killed | 0; one builder wording fix | 187,883; 5h 32% -> 52% | 13:33:59–13:54:01 |
| 2026-12-13 | PR #55 (4b.1): full gate on ad84d34 PASS (win 1371/0/44, linux 1393/0/22, CORE PASS), run by the owner because the guard refused the builder's command | gate, small | Claude Sonnet 5.5 medium (PR), owner (gate) | PASS | 0 | n/a | n/a |
| 2026-12-13 | 4b.2 follow-up: reworded lessons need evidence; PR number on every usage row | implementation and tests, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 172 passed, 2 skipped, plus 78 locked; 14/14 mutations killed | 0 | 74,982; 5h 52% -> 57% | 14:26:38–14:32:22 |
| 2026-12-13 | 4b.2: a removed lesson needs a retire record; new cases in their own test file | fix and tests, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 186 passed, 2 skipped; 11/11 mutations killed | 0 | 198,611; 5h 57% -> 67% | 14:50:07–15:05:10 |
| 2026-12-13 | Step 5 design (#60) | design, large | Codex gpt-6.2-astra high (planned gpt-6.3-astra, refused by CLI 0.174.0), revision gpt-6.2-sol medium; Claude Sonnet 5.5 medium builder | 1 of 1 | 0 | 101,262 + 67,515; builder 120,489 | 18:54-19:26 |

## Log lines, moved 17 Dec

- 2026-12-13 16:10–16:15 UTC, fence rule fix (small, rule text and two tests), Codex GPT-6.2 Sol medium planned and actual, 72,790 tokens, 5h 0% -> 6%, 8/8 mutations. Start log: 100% left, 300 min to reset, usual cost about 6%.
- 2026-12-13, review of rename head a5e913d: Vibe mistral-large-4-0 medium, NOT CLEAN, 1 medium (builder: false positive, proposed tests are not collected by the gate) and 3 low (on lines copied from the locked test), 133 s, prompt 121,407 characters.
- 2026-12-13 16:30–16:34 UTC, guard test mutation check (small), Codex GPT-6.2 Sol medium, 110,648 tokens, 5h 6% -> 10%, 24/28. Start log: 94% left, about 280 min to reset, usual cost about 6%.
- 2026-12-13 16:36–16:41 UTC, guard test fix round, Codex GPT-6.2 Sol medium, 5h 10% -> 15%, 41/42, tokens n/a. Start log: 90% left, about 270 min to reset, usual cost about 6%.
- 2026-12-13, review of locked head 7c5285d (PR #56): Vibe mistral-large-4-0 medium, CLEAN, 3 low (1 false positive on lock moves), 131 s, prompt 100,751 characters. Gate PASS by the owner.
- 2026-12-13 17:15–17:20 UTC, shared core 4b.3 container checks (medium), Codex GPT-6.2 Sol medium planned and actual, 164,767 tokens, 5h 15% -> 23%, 4/11 mutations, design gaps reported. Start log: 85% left, about 235 min to reset, usual cost about 6%.
- 2026-12-13 17:21–17:26 UTC, 4b.3 fix round 1 (small), Codex GPT-6.2 Sol medium, 84,339 tokens, 5h 23% -> 29%, 7/7. Start log: 77% left, about 230 min to reset, usual cost about 6%.
- 2026-12-13, review of step 4b head 94065ba: Vibe mistral-large-4-0 medium, CLEAN, 1 low (print encoding in the retirement helper), 289 s of a 300 s limit, prompt 182,012 characters.
- 2026-12-13, review of locked step 4b head 60a355b: Vibe mistral-large-4-0 medium, NOT CLEAN, 1 high (real: lesson evidence cited the proposed test path, emptied by the lock), 2 low, 161 s, prompt 192,409 characters.
- 2026-12-13, review of step 4b head 12ac454 after fix round 2: Vibe mistral-large-4-0 medium, CLEAN, no findings, 193 s, prompt 192,848 characters.
- 2026-12-13, review of records head de42d1a (PR #58): Vibe mistral-large-4-0 medium, CLEAN, no findings, 84 s, prompt 107,339 characters. Gate PASS by the builder.
