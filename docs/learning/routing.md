# Routing

Which tool, model and effort for which task type.
Written by Claude Code; `/end-session` adds at most 3 lines per session.
Cap: 150 lines; older rows move to `routing-archive.md` (never deleted; the 5-task review reads both).

| Task type | Tool | Model | Effort | Note |
|-----------|------|-------|--------|------|
| Spec, tests, first pass of hard code | Codex | gpt-6.2-astra | high | |
| Fix rounds | Codex | gpt-6.2-astra | medium | |
| Simple tools, docs, small fixes | Codex | gpt-6.2-sol | medium | |
| Plans, security decisions, findings above low, hooks/settings, approval questions | Claude | Opus | high | |
| Routine: gate (until `scripts/gate`), git, PR, summaries, approved small fixes | Claude | Sonnet (subagent) | medium | |
| Probes | Claude | Haiku | default | |
| Diff, test and spec reviews | Vibe | default | default | |

## Observed cost
- c1 astra high: 4.33M in (97% cached) / 15.6k out.
- c1 fix round 1 astra medium: 1.07M in / 4.8k out.
- c1 fix round 2 astra medium: 426k in / 3k out.
- c2 astra high: hit the 5-hour limit after ~5 min (usage before c2 not measured).
| Budget mode (PLAN 29) | Claude Sonnet medium orchestrates; Codex specs, tests, code; Vibe reviews | Sonnet | medium | on at weekly >85%, paid credits or the user's word |
| Split then route (PLAN 30) | Codex | astra for hard, sol for easy sub-tasks | high / medium | start cheap when unsure; escalate after 2 failed gates; log each split here |
| Result 6 Dec (PR #23) | Codex hard part astra high 68k; easy part and mutation check sol medium 45k to 81k; fix rounds astra medium 16k and 22k | astra / sol | high / medium | split by hard/easy worked; no escalation needed |
| Result 6 Dec (PR #26) | Codex | gpt-6.2-sol | medium (style fix low) | small code, tests and mutation checks: 9 runs, 194k tokens, no escalation |

## Mode comparison

Filled by `scripts/harvest_check.py` from `docs/USAGE.md` (averages per PR; PLAN point 37). Don't edit the block.

<!-- mode-comparison:start -->
| Mode | PRs | Claude tokens | Euros | Codex tokens | My minutes | Fix rounds | Gate failures | Vibe findings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| budget | 7 | 9.31M | €6.12 | 0.25M (n=6) | 95 (n=6) | 2.3 | 0.5 (n=6) | 6 (n=6) |
| normal | 8 | 80.60M (n=2) | €5.32 (n=2) | 0.17M (n=3) | 127.5 | 2.2 | 0.2 (n=6) | 6.5 (n=6) |
<!-- mode-comparison:end -->

## Mode switches

One line per switch (PLAN point 39): date; from → to; usage at the switch; suggested by; the user's answer; changed afterwards.

## Weekly threshold

One line per week (PLAN point 40). Threshold now: 85%.
Line: week ending; threshold; % at the switch; ran out before the reset (paid €); unused % at the reset.

- 2026-12-07: Mistral (Vibe) is about 1% used (€1.62 of €255 this month): candidate for more Vibe reviews later.

## Swaps

One line per swap (PLAN point 45): date; role; from → to; reason; result; wait hours avoided.

## Capacity log

One line per task: date; task; size; model; estimate; real.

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
- 2026-12-10; PR (d) total; Claude Opus 5.5 high; plan 9–17 % of the week (60–120M), revised after d3 to 3.5 % best / 7 % cautious for the rest; real: W 20→25 % (5 points) for 42.2M total, session 34→75 %. The plan was high by about 2x; the revised high end was right, the best estimate low (review, mutation and fix rounds cost more than d1–d4 suggested).

## Tasks

One row per task, every model (user, 8 Dec). After 5 tasks of a type, propose the cheapest model+effort that still passes; step back up if fix rounds rise. Capacity routing uses these rows for fit estimates.

Tokens are the figure the tool itself reports (Codex "tokens used", cached input not counted; Vibe `total_tokens`); times are measured, UTC. A figure nobody reported is written `n/a`, never estimated.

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
| 2026-12-10 | Host tools diff (f679505) | Mistral Large 4, medium, via the worker | 1 low accepted (`--accept-finding` list stored uncapped; bounded by the findings cap and the owner's command) | 1 low (cp1253 print: `console_print` already replaces) | 37,468 | n/a (122.4 s, $0 reported) |
| 2026-12-10 | Skill diff (12e78a6) | Mistral Large 4, medium, via the worker | 1 low accepted (scratch .sh step) | 0 | see `runs/host/12e78a6…/review.json` | n/a |
| 2026-12-10 | Host tools mutation cases (871368b) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 44,647 | n/a (182.6 s, $0 reported) |
| 2026-12-10 | 17 new test cases + 2 findings rows (bfda420) | Mistral Large 4, medium, via the worker | 0 | 1 (medium: "constant vs itself"; it compares with the literal 600, mutation killed; owner agreed) | 18,596 | n/a (30.5 s elapsed, $0 reported) |
| 2026-12-10 | T3 diff, 2 reviews (ad74bdb, 200cf15) | Mistral Large 4, medium, via the worker | 1 medium + 1 low fixed, then CLEAN with 2 low accepted | 0 | 40,422 and 40,819 | n/a (162 s and 164 s elapsed, $0 reported) |
| 2026-12-09 | T1 docs diff, 4 reviews (e72e6b7, 761583d, 87c0e45) | Mistral Large 4 via the worker | 6 low (5 fixed, 1 accepted) | 0 | see `runs/host/<commit>/review.json` | n/a |
| 2026-12-09 | T2 diff, 5 reviews (1d6c933 to 95181dd) | Mistral Large 4 via the worker | 1 medium and 3 low fixed, 2 low left and logged | 2 (locked-test pin, already answered) | see `runs/host/<commit>/review.json` | n/a |
| 2026-12-10 | PR (d) d1–d5 + review and mutation fixes (Claude-only baseline, MVP item 7) | backend + compose, large (d3 hard) | Claude Opus 5.5, high (planned: same) | host gate 1 of 1 (Windows 1172, Linux 1197) | 2 (review lows, mutation gaps) | 42.2M total, 0.39M w/o cache reads (20:28–21:50); session 34→75 %, W 20→25 % | 20:28–21:50 |
| 2026-12-10 | PR (d) mutation check | tests, medium | Codex gpt-6.2-sol, medium (planned: same) | n/a | 0 (Claude fixed the 15 gaps) | 34,786 + 61,957 | 21:28–21:31, 21:31–21:38 |

## Reviews

One row per review (user, 8 Dec). Large 4 stays the default; after 5 reviews, propose trying a Flash model on small diffs.

Record the Vibe effort reported for each review alongside its model. Use `n/a` when the review does not report it. The owner's Windows Vibe 3.2.0 interactive login probe displayed Mistral Large 4 at medium effort. The two timed-out headless reviews did not record effort.

Cost: the tool reports $0, so the real cost is the screenshot's: €1.82 → €1.94 of €255 for the four reviews of 8 Dec (about €0.03 each).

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
| 2026-12-10 | PR (d) d1–d5 (68d058b) | Mistral Large 4, medium, via the worker | 4 low, all fixed in fix round 1 (2 fixture writes without `newline`, 1 constant-vs-itself assert, 1 real fail-open edge in `hold()`: a work that swallows the stop returned success; new test fails on the old code) | 0 | 63,105 | n/a (174.2 s elapsed, $0 reported) |
| 2026-12-10 | PR (d) final head with the mutation tests (5341767) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | see `runs/host/5341767…/review.json` | n/a ($0 reported) |

## Orchestrator pilot

One line per session (PLAN point 47a): date; orchestrator; PR; gate passes/fails; fix rounds; cost; the user's manual steps for that PR.

- 2026-12-07; Claude (building the pilot); no PR yet; Linux gate pass, Windows tests pass; 2 fix rounds; about €5 and Codex 0.25M; user: 2 chat screen tests, 1 lock approval.
- 2026-12-08; Claude (building the pilot); PR from chore/codex-orchestrator; host gate Linux pass, full gate red only for approved locks; 3 fix rounds; about €6.63 and Codex 0.37M; user: 1 approval, balance screenshots.

Note 2026-12-09: `worker_review.py` lives only in the Codex clone's `runs/host/`; moving it into the repo belongs with T2 or later.

## Pilot part cap

One line per part (cap 250k Codex+Vibe tokens, cached input not counted): part; actual; cap.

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

- 2026-12-12 16:11–16:11 UTC, mechanical finish (small), Codex GPT-6.2 Sol (`gpt-6.2-sol`), medium per owner. Added the vault handoff and finalized the commit. Tokens and usage delta n/a. No additional fix rounds or formal gates. Prior container suite and mutation results carried forward.
