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
| normal | 9 | 71.10M (n=3) | €5.32 (n=2) | 0.17M (n=3) | 153.3 | 2.6 | 0.7 (n=7) | 9.6 (n=7) |
<!-- mode-comparison:end -->

## Mode switches

One line per switch (PLAN point 39): date; from → to; usage at the switch; suggested by; the user's answer; changed afterwards.

## Weekly threshold

One line per week (PLAN point 40). Threshold now: 85%.
Line: week ending; threshold; % at the switch; ran out before the reset (paid €); unused % at the reset.

## Swaps

One line per swap (PLAN point 45): date; role; from → to; reason; result; wait hours avoided.

## Capacity log

One line per task: date; task; size; model; estimate; real.

- 2026-12-12; budget rule change (owner): Astra high needs at least 60 % of the Codex 5h window left (was 90 %). Reason: the step 4 design run used 8 %, the revision 13 %.
- 2026-12-12; budget rule change (owner), replaces the line above: every Codex run starts a job only with at least 30 % of the 5h window left, otherwise it stops and asks; holds until step 5 replaces it.

## Tasks

One row per task, every model (user, 8 Dec). After 5 tasks of a type, propose the cheapest model+effort that still passes; step back up if fix rounds rise. Capacity routing uses these rows for fit estimates.

Tokens are the figure the tool itself reports (Codex "tokens used", cached input not counted; Vibe `total_tokens`); times are measured, UTC. A figure nobody reported is written `n/a`, never estimated.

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
| 2026-12-12 | Step 4a builder session (#48 to #52), closeout | orchestration, large | Claude Sonnet 5.5 medium (planned: same) | 4 red host gates, expected ones left out | 5 | 1.21M tokens without cache reads, 52.1M total (transcript) | 17:15–23:10 |
| 2026-12-12 | Label until Wed 16 Dec: `tight: Claude` (owner): builder stays on Sonnet medium, work moves to Codex where possible | capacity | n/a | n/a | n/a | Claude week 50% on day 4 | 23:30 |
| 2026-12-13 | Offline pytest and Ruff in the Codex container; author model: Codex (GPT-6.2 Sol medium) | implementation and tests, medium | Codex GPT-6.2 Sol, medium (planned: same) | n/a (pre-review). pytest in container: yes, from a leftover copy under `runs/` of the 4a.2 run, not the image (165 passed, 2 skipped, 4 deselected). Ruff in container: no (unavailable). Launch: hand-typed `codex exec` by the builder, 45-min limit; blocked commands: none | 0 | 115,253 | 10:48:52–10:55:48 |
| 2026-12-13 | #53 review row (carried over): see Reviews | review | Mistral Large 4, medium | full gate PASS win 1327/0/44, linux 1353/0/18, CORE PASS | 0 | 30,179 | n/a |
| 2026-12-13 | Container checks mutation run (aeb3c47) | mutation check and proposed-test fix, small | Codex GPT-6.2 Sol, medium (planned: same) | n/a. Codex container pytest 5 passed, 2 skipped, 4 deselected. Mutations 19/24 before and 24/24 after, with one equivalent excluded. Ruff unavailable. Launch: hand-typed, blocked commands: none | 1 | 90,984 | 11:06:40–11:12:30 |
| 2026-12-13 | Container checks fix: `codex_image.ps1` default root (builder-authored, author model: Claude) | fix, tiny | Claude Sonnet 5.5, medium | review CLEAN, Linux-only gate 1353/0/18; rebuild by the owner (local 80663c4734a8, pre-checks e893f380ceab), live tests 13 passed; leftover pytest copy deleted from the Codex clone | 1 | n/a | n/a |
| 2026-12-13 | Container live tests: skip fixture with `ARGUS_REQUIRE_LIVE` (builder-authored, author model: Claude) | test fix, tiny | Claude Sonnet 5.5, medium | four cases shown before the lock | 1 | n/a | n/a |

## Reviews

One row per review (user, 8 Dec). Large 4 stays the default; after 5 reviews, propose trying a Flash model on small diffs.

Record the Vibe effort reported for each review alongside its model. Use `n/a` when the review does not report it. The owner's Windows Vibe 3.2.0 interactive login probe displayed Mistral Large 4 at medium effort. The two timed-out headless reviews did not record effort.

Cost: the tool reports $0, so the real cost is the screenshot's: €1.82 → €1.94 of €255 for the four reviews of 8 Dec (about €0.03 each).

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-12 | Step 4 brief + design (2bd8181) | Mistral Large 4, medium, via the worker | 1 medium (design saved in `docs/design/`, brief says `docs/plans/`); open, owner to decide | 0 | 34,283 | n/a (83.66 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 revised design (cbbce7b) | Mistral Large 4, medium, via the worker | 1 medium (header vs the 3,500-character pilot cap), 2 low (brief's budget line, brief's design model); first try timed out at 300 s, 1 retry | 0 | 42,075 | n/a (93.94 s elapsed for the retry, $0 reported) |
| 2026-12-12 | Step 4 design edit (0028f85) | Mistral Large 4, medium, via the worker | CLEAN; 2 low (reviewer `effort = "script"` wording; budget rule not in `docs/PLAN.md`), open | 0 | 41,469 | n/a (39.75 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.1 (df6a7bf) | Mistral Large 4, medium, via the worker | 1 medium (design §11 still says 60 %; the brief's 30 % replaces it), 2 low (budget lines under the capacity log; AGENTS not updated until the cutover); open | 0 | 88,969 | n/a (251.16 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.2 (a454c60) | Mistral Large 4, medium, via the worker | NOT RUN: branch diff 230,878 bytes is over the 200,000 review cap; owner to decide | n/a | 0 | n/a |
| 2026-12-12 | Step 4 plan documents (da77c43) | Mistral Large 4, medium, via the worker | 1 low (brief's stale 60 % clause) | 2 (medium: length unit; low: the two baselines) | 43,247 | n/a (40.38 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 plan documents, wording fixes (565342e) | Mistral Large 4, medium, via the worker | 1 low (30 % rule before the PLAN update), 1 low already agreed (reviewer `effort`) | 1 medium (design:272, Windows run ignored) | 47,194 | n/a (75.8 s elapsed, $0 reported) |
| 2026-12-12 | Step 4a part1 (eb2d99f, #49) | Mistral Large 4, medium, via the worker | CLEAN; 1 low (the obsolete-file check skips the repo root and non-Markdown files; for 4a.4) | 1 low (`test_no_escape` skipped on Windows; Linux runs it) | 75,777 | n/a (210.64 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.3 (1b17a24) | Mistral Large 4, medium, via the worker | CLEAN; 1 low (two items numbered 13 in `expertise/reviewer.md`) | 1 low (PowerShell cases skip on Linux; the full gate's Windows half runs them) | 51,935 | n/a (182.61 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.3 gate fix (755ab60) | Mistral Large 4, medium, via the worker | 1 low (two items numbered 13 in the reviewer guide) | 1 low (`session_host.py:251` guard) | 59,917 | n/a (144.8 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.4 (6a5be3b) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it did not catch the missing PLAN budget rule) | 0 | 78,762 | n/a (227.06 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.5 (33ab2bf) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it did not catch the missing closeout counts) | 0 | 19,504 | n/a (49.78 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.5 closeout line (ed120bf) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 20,549 | n/a (30.67 s elapsed, $0 reported) |
| 2026-12-12 | #47 (e36aef3, then bd2b95d) | Mistral Large 4, medium, via the worker | CLEAN; 2 low on bd2b95d (one is the resume-skips-base-refresh, cleanup list) | 0 | 53,673 and 60,922 | n/a (123.73 s and 209.64 s) |
| 2026-12-12 | Step 4 phase 4a.5 lock (94de084) | Mistral Large 4, medium, via the worker | 1 low (design wording) | 0 | 29,404 | n/a (91.03 s) |
| 2026-12-12 | Step 4 part3 PR head (c5fae71), #52 | Mistral Large 4, medium, via the worker | 1 low (stale `git mv -f` rows, fix in 4b) | 0 | 28,569 | n/a (73.14 s); host full gate PASS win 1327/0/44, linux 1353/0/18, CORE PASS |
| 2026-12-12 | Step 4 phase 4a.4 fix (724b746) | Mistral Large 4, medium, via the worker | 2 low (an OSError from `core_events.record` only warns: `gate.py:511`, `generate_core.py:173`; open) | 0 | 82,009 | n/a (168.56 s elapsed, $0 reported) |
| 2026-12-12 | Archive PR #50 (0b7d911) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 20,896 | n/a (18.39 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 part2 PR head (cbb6f32), attempts 1 and 2: TIMED OUT at 300 s | Mistral Large 4, medium, via the worker | n/a | n/a | n/a | n/a (about 300 s each; second 300.59 s; prompt 174,921 characters) |
| 2026-12-12 | Step 4 part2 PR head (cbb6f32), attempt 3: CLEAN, PR #51 | Mistral Large 4, medium, via the worker | 3 low (no test at the 8,192-byte evidence cap, `core_gate.py:103`; the two event-write warnings, `gate.py:511` and `generate_core.py:173`, planned as a 4b alarm); open | 0 | 83,175 | n/a (227.81 s elapsed, $0 reported; prompt 174,921 characters) |
| 2026-12-12 | #53 closeout (f82b0b6) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 30,179 | n/a (42.98 s) |
| 2026-12-13 | Codex container checks (aeb3c47) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS; it missed the empty `$PSScriptRoot` default that stops `codex_image.ps1` without `-Root`) | 0 | 60,373 | n/a (188.45 s elapsed, $0 reported) |
| 2026-12-13 | Codex container checks, script fix (3201b15) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 58,364 | n/a (97.56 s elapsed, $0 reported) |

## Review size and time per PR

Hook (owner, 12 Dec). Recorded: one row per review, from `runs/host/<sha>/review.json` and the diff against `github/master`. Measured: bytes against the 200,000 cap, seconds against the 300 s limit. Reviewed at `/end-session` and in Dot's 5-day review: raise the warning level (150,000 bytes) or split earlier from the data. Reverted: drop this section and the warning.

| Date | PR, head | Diff bytes | Review seconds | Tokens |
|------|----------|------------|----------------|--------|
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

## Orchestrator pilot

One line per session (PLAN point 47a): date; orchestrator; PR; gate passes/fails; fix rounds; cost; the user's manual steps for that PR.

## Pilot part cap

One line per part (cap 250k Codex+Vibe tokens, cached input not counted): part; actual; cap.

- 2026-12-12 16:11–16:11 UTC, mechanical finish (small), Codex GPT-6.2 Sol (`gpt-6.2-sol`), medium per owner. Added the vault handoff and finalized the commit. Tokens and usage delta n/a. No additional fix rounds or formal gates. Prior container suite and mutation results carried forward.

- 2026-12-12 18:45–18:56 UTC, shared core 4a.1 (medium, source extraction and validator), Codex GPT-6.2 Sol medium planned and observed. Phase commit contains this row, started at `56975cb`. Container checks passed, 18 tests and 7/7 mutations, one retry after formatting the descriptor arrays. Host gate and Vibe review pending. At verification the session had recorded 75,861 uncached-input plus output tokens and the 5-hour window went from 66% to 60% left.
- 2026-12-12, 4a.2 deviation: the Codex container's offline cache had no Linux Ruff wheel, so Codex ran Ruff on the Windows host (its code had no review yet). The builder's verification ran the branch code only in the gate's Linux-only container.

- 2026-12-12 20:25–20:39 UTC, shared core 4a.3 (large, delivery and migration), Codex GPT-6.2 Sol medium per the session assignment. One fix round, 214 container tests passed, 3 skipped, 5/5 mutations killed, no formal gate or Vibe review. Owner reported 43% five-hour and 91% weekly remaining at start. Ending usage and tokens n/a. Builder review and Windows rehearsal pending.

- 2026-12-12 21:01–21:16 UTC, shared core 4a.4 (large, trusted gate integration), Codex GPT-6.2 Sol medium planned and actual. 36 phase and 3 legacy assertion checks, one verification fix round, 6/6 mutations, no formal gate or Vibe review. Owner read 33% five-hour and 90% weekly remaining at start, ending usage and tokens n/a.
