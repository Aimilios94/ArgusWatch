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

- 2026-12-10; PR (d) total; Claude Opus 5.5 high; plan 9–17 % of the week (60–120M), revised after d3 to 3.5 % best / 7 % cautious for the rest; real: W 20→25 % (5 points) for 42.2M total, session 34→75 %. The plan was high by about 2x; the revised high end was right, the best estimate low (review, mutation and fix rounds cost more than d1–d4 suggested).
- 2026-12-12; budget rule change (owner): Astra high needs at least 60 % of the Codex 5h window left (was 90 %). Reason: the step 4 design run used 8 %, the revision 13 %.
- 2026-12-12; budget rule change (owner), replaces the line above: every Codex run starts a job only with at least 30 % of the 5h window left, otherwise it stops and asks; holds until step 5 replaces it.

## Tasks

One row per task, every model (user, 8 Dec). After 5 tasks of a type, propose the cheapest model+effort that still passes; step back up if fix rounds rise. Capacity routing uses these rows for fit estimates.

Tokens are the figure the tool itself reports (Codex "tokens used", cached input not counted; Vibe `total_tokens`); times are measured, UTC. A figure nobody reported is written `n/a`, never estimated.

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-10 | PR (d) d1–d5 + review and mutation fixes (Claude-only baseline, MVP item 7) | backend + compose, large (d3 hard) | Claude Opus 5.5, high (planned: same) | host gate 1 of 1 (Windows 1172, Linux 1197) | 2 (review lows, mutation gaps) | 42.2M total, 0.39M w/o cache reads (20:28–21:50); session 34→75 %, W 20→25 % | 20:28–21:50 |
| 2026-12-10 | PR (d) mutation check | tests, medium | Codex gpt-6.2-sol, medium (planned: same) | n/a | 0 (Claude fixed the 15 gaps) | 34,786 + 61,957 | 21:28–21:31, 21:31–21:38 |
| 2026-12-12 | Step 4 design, shared core + applied lessons (2bd8181) | design, large | Codex GPT-6.3 Astra, high (planned: GPT-6.2 Astra, high) | n/a (design only) | 0 | 5h window left 95 % → 87 % (owner); tokens n/a | n/a–17:41 (commit time) |
| 2026-12-12 | Step 4 design revision (cbbce7b) | design fix, medium | Codex GPT-6.3 Astra, high | n/a (design only) | 1 | 5h window left 86 % → 73 % (owner); tokens n/a | n/a |
| 2026-12-12 | Step 4 design edit, six fixes (0028f85) | design fix, small | Codex GPT-6.2 Sol, medium (planned: same) | n/a (docs only, no tests run) | 2 | 5h window left 73 % → 67 % (owner); tokens n/a | n/a |
| 2026-12-12 | Step 4 phase 4a.1, core sources and roster validator (df6a7bf): PASS | source extraction, medium | Codex GPT-6.2 Sol, medium (planned: same) | n/a (no gate; container 18 passed, Ruff, 7/7 mutations; host rerun 18 passed, Ruff) | 0 | 5h window left 59 % at the end (owner); Codex's own reading 66 % → 60 %, 75,861 tokens | 18:45–18:56 |
| 2026-12-12 | Step 4 phase 4a.2, indexed generation and Dot checklist (a454c60): FAIL at builder verification (Codex reported PASS) | implementation and fixtures, medium | Codex GPT-6.2 Sol, medium (planned: same) | 0 of 1 (Linux-only gate: 1261 passed, 1 locked failed, 2 Ruff I001; proposed 48 passed; Codex container 51 passed, 6/6 mutations) | 1 (inside the run); gate fix round in the next row | 5h window left 57% → 46% (owner); Codex's reading at verification 48%, 89,408 tokens | 19:18–19:31 |
| 2026-12-12 | Step 4 phase 4a.2 fix round 1 (98ab12b): PASS | fix, small | Codex GPT-6.2 Sol, medium (planned: same) | 1 of 1 (Linux-only gate: 1262 passed, Ruff ok; proposed 48 passed; Codex container 59 passed; reported 3 files +6 −2, actual 5 files +67 −65) | 1 | 5h window 45% at the start (owner), no closing reading; tokens n/a | n/a |
| 2026-12-12 | Step 4 phase 4a.3, delivery and migration (1b17a24): FAIL at builder verification | implementation, large | Codex GPT-6.2 Sol, medium (planned: same) | 0 of 1 (Linux-only gate 1262 passed, newline check 1: `scripts/build_prompt.py:172`, an older line; proposed win 54/0/1, linux 53/0/2; rehearsal all steps ok) | 1 (inside the run); gate fix pending | 43% five-hour left at start (owner, 20:25); unknown at end | 20:25–20:39. Rule-11 deviation: by its own account Ruff ran with a cached Windows executable, which the container cannot run; no other trace. Its PowerShell cases were skipped in the container, not run |

## Reviews

One row per review (user, 8 Dec). Large 4 stays the default; after 5 reviews, propose trying a Flash model on small diffs.

Record the Vibe effort reported for each review alongside its model. Use `n/a` when the review does not report it. The owner's Windows Vibe 3.2.0 interactive login probe displayed Mistral Large 4 at medium effort. The two timed-out headless reviews did not record effort.

Cost: the tool reports $0, so the real cost is the screenshot's: €1.82 → €1.94 of €255 for the four reviews of 8 Dec (about €0.03 each).

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-10 | PR (d) d1–d5 (68d058b) | Mistral Large 4, medium, via the worker | 4 low, all fixed in fix round 1 (2 fixture writes without `newline`, 1 constant-vs-itself assert, 1 real fail-open edge in `hold()`: a work that swallows the stop returned success; new test fails on the old code) | 0 | 63,105 | n/a (174.2 s elapsed, $0 reported) |
| 2026-12-10 | PR (d) final head with the mutation tests (5341767) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | see `runs/host/5341767…/review.json` | n/a ($0 reported) |
| 2026-12-12 | Step 4 brief + design (2bd8181) | Mistral Large 4, medium, via the worker | 1 medium (design saved in `docs/design/`, brief says `docs/plans/`); open, owner to decide | 0 | 34,283 | n/a (83.66 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 revised design (cbbce7b) | Mistral Large 4, medium, via the worker | 1 medium (header vs the 3,500-character pilot cap), 2 low (brief's budget line, brief's design model); first try timed out at 300 s, 1 retry | 0 | 42,075 | n/a (93.94 s elapsed for the retry, $0 reported) |
| 2026-12-12 | Step 4 design edit (0028f85) | Mistral Large 4, medium, via the worker | CLEAN; 2 low (reviewer `effort = "script"` wording; budget rule not in `docs/PLAN.md`), open | 0 | 41,469 | n/a (39.75 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.1 (df6a7bf) | Mistral Large 4, medium, via the worker | 1 medium (design §11 still says 60 %; the brief's 30 % replaces it), 2 low (budget lines under the capacity log; AGENTS not updated until the cutover); open | 0 | 88,969 | n/a (251.16 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.2 (a454c60) | Mistral Large 4, medium, via the worker | NOT RUN: branch diff 230,878 bytes is over the 200,000 review cap; owner to decide | n/a | 0 | n/a |
| 2026-12-12 | Step 4 plan documents (da77c43) | Mistral Large 4, medium, via the worker | 1 low (brief's stale 60 % clause) | 2 (medium: length unit; low: the two baselines) | 43,247 | n/a (40.38 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 plan documents, wording fixes (565342e) | Mistral Large 4, medium, via the worker | 1 low (30 % rule before the PLAN update), 1 low already agreed (reviewer `effort`) | 1 medium (design:272, Windows run ignored) | 47,194 | n/a (75.8 s elapsed, $0 reported) |
| 2026-12-12 | Step 4a part1 (eb2d99f, #49) | Mistral Large 4, medium, via the worker | CLEAN; 1 low (the obsolete-file check skips the repo root and non-Markdown files; for 4a.4) | 1 low (`test_no_escape` skipped on Windows; Linux runs it) | 75,777 | n/a (210.64 s elapsed, $0 reported) |
| 2026-12-12 | Step 4 phase 4a.3 (1b17a24) | Mistral Large 4, medium, via the worker | CLEAN; 1 low (two items numbered 13 in `expertise/reviewer.md`) | 1 low (PowerShell cases skip on Linux; the full gate's Windows half runs them) | 51,935 | n/a (182.61 s elapsed, $0 reported) |

## Review size and time per PR

Hook (owner, 12 Dec). Recorded: one row per review, from `runs/host/<sha>/review.json` and the diff against `github/master`. Measured: bytes against the 200,000 cap, seconds against the 300 s limit. Reviewed at `/end-session` and in Dot's 5-day review: raise the warning level (150,000 bytes) or split earlier from the data. Reverted: drop this section and the warning.

| Date | PR, head | Diff bytes | Review seconds | Tokens |
|------|----------|------------|----------------|--------|
| 2026-12-12 | #48, da77c43 | 96,091 | 40.38 | 43,247 |
| 2026-12-12 | #48, 565342e | 96,072 | 75.8 | 47,194 |
| 2026-12-12 | #49, eb2d99f (over the 150,000 warning level) | 155,694 | 210.64 | 75,777 |
| 2026-12-12 | part2, 1b17a24 (4a.3 only) | 84,275 | 182.61 | 51,935 |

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

- 2026-12-12 18:45–18:56 UTC, shared core 4a.1 (medium, source extraction and validator), Codex GPT-6.2 Sol medium planned and observed. Phase commit contains this row, started at `56975cb`. Container checks passed, 18 tests and 7/7 mutations, one retry after formatting the descriptor arrays. Host gate and Vibe review pending. At verification the session had recorded 75,861 uncached-input plus output tokens and the 5-hour window went from 66% to 60% left.
- 2026-12-12, 4a.2 deviation: the Codex container's offline cache had no Linux Ruff wheel, so Codex ran Ruff on the Windows host (its code had no review yet). The builder's verification ran the branch code only in the gate's Linux-only container.

- 2026-12-12 20:25–20:39 UTC, shared core 4a.3 (large, delivery and migration), Codex GPT-6.2 Sol medium per the session assignment. One fix round, 214 container tests passed, 3 skipped, 5/5 mutations killed, no formal gate or Vibe review. Owner reported 43% five-hour and 91% weekly remaining at start. Ending usage and tokens n/a. Builder review and Windows rehearsal pending.
