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
| 2026-12-12 | Step 4a builder session (#48 to #52), closeout | orchestration, large | Claude Sonnet 5.5 medium (planned: same) | 4 red host gates, expected ones left out | 5 | 1.21M tokens without cache reads, 52.1M total (transcript) | 17:15–23:10 |
| 2026-12-12 | Label until Wed 16 Dec: `tight: Claude` (owner): builder stays on Sonnet medium, work moves to Codex where possible | capacity | n/a | n/a | n/a | Claude week 50% on day 4 | 23:30 |
| 2026-12-13 | Offline pytest and Ruff in the Codex container; author model: Codex (GPT-6.2 Sol medium) | implementation and tests, medium | Codex GPT-6.2 Sol, medium (planned: same) | n/a (pre-review). pytest in container: yes, from a leftover copy under `runs/` of the 4a.2 run, not the image (165 passed, 2 skipped, 4 deselected). Ruff in container: no (unavailable). Launch: hand-typed `codex exec` by the builder, 45-min limit; blocked commands: none | 0 | 115,253 | 10:48:52–10:55:48 |
| 2026-12-13 | #53 review row (carried over): see Reviews | review | Mistral Large 4, medium | full gate PASS win 1327/0/44, linux 1353/0/18, CORE PASS | 0 | 30,179 | n/a |
| 2026-12-13 | Container checks mutation run (aeb3c47) | mutation check and proposed-test fix, small | Codex GPT-6.2 Sol, medium (planned: same) | n/a. Codex container pytest 5 passed, 2 skipped, 4 deselected. Mutations 19/24 before and 24/24 after, with one equivalent excluded. Ruff unavailable. Launch: hand-typed, blocked commands: none | 1 | 90,984 | 11:06:40–11:12:30 |
| 2026-12-13 | Container checks fix: `codex_image.ps1` default root (builder-authored, author model: Claude) | fix, tiny | Claude Sonnet 5.5, medium | review CLEAN, Linux-only gate 1353/0/18; rebuild by the owner (local 80663c4734a8, pre-checks e893f380ceab), live tests 13 passed; leftover pytest copy deleted from the Codex clone | 1 | n/a | n/a |
| 2026-12-13 | Container live tests: skip fixture with `ARGUS_REQUIRE_LIVE` (builder-authored, author model: Claude) | test fix, tiny | Claude Sonnet 5.5, medium | four cases shown before the lock | 1 | n/a | n/a |
| 2026-12-13 | Container checks: full gate on 213b8e9 FAILED (routing.md at 152 lines, log cap 150); rows archived | log fix, tiny | Claude Sonnet 5.5, medium | 0 of 1 (win 1335/1/44, linux 1357/1/22, CORE PASS) | 1 | n/a | n/a |
| 2026-12-13 | Container checks: full gate on aba239a, PR #54 (merged, 735f8eb) | gate, small | Claude Sonnet 5.5, medium | 1 of 2 (first FAIL: builder typo in the scratch scope list, tests passed; then PASS win 1336/0/44, linux 1358/0/22, CORE PASS) | 0 | n/a | n/a |
| 2026-12-13 | 4b.1 duty fix: learning-log exclusion rule and power-loss lesson tags (builder-authored, author model: Claude Sonnet 5.5) | docs and rule fix, small | Claude Sonnet 5.5 medium | pre-review; regenerated without a model run | 1 | n/a | n/a |
| 2026-12-13 | 4b.1 fix round 1: mutation score needs killed plus accepted to equal total | fix, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 126 passed, 2 skipped; 9/9 mutations killed | 1 | 31,797; 5h 30% -> 32% | 13:18:30–13:21:25 |
| 2026-12-13 | Step 4b.2: harvest, alarms, gate lesson enforcement, evidence re-verification | implementation and tests, large | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 503 passed, 3 skipped; 46/46 mutations killed | 0; one builder wording fix | 187,883; 5h 32% -> 52% | 13:33:59–13:54:01 |
| 2026-12-13 | PR #55 (4b.1): full gate on ad84d34 PASS (win 1371/0/44, linux 1393/0/22, CORE PASS), run by the owner because the guard refused the builder's command | gate, small | Claude Sonnet 5.5 medium (PR), owner (gate) | PASS | 0 | n/a | n/a |
| 2026-12-13 | 4b.2 follow-up: reworded lessons need evidence; PR number on every usage row | implementation and tests, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 172 passed, 2 skipped, plus 78 locked; 14/14 mutations killed | 0 | 74,982; 5h 52% -> 57% | 14:26:38–14:32:22 |
| 2026-12-13 | 4b.2: a removed lesson needs a retire record; new cases in their own test file | fix and tests, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 186 passed, 2 skipped; 11/11 mutations killed | 0 | 198,611; 5h 57% -> 67% | 14:50:07–15:05:10 |

## Reviews

One row per review (user, 8 Dec). Large 4 stays the default; after 5 reviews, propose trying a Flash model on small diffs.

Record the Vibe effort reported for each review alongside its model. Use `n/a` when the review does not report it. The owner's Windows Vibe 3.2.0 interactive login probe displayed Mistral Large 4 at medium effort. The two timed-out headless reviews did not record effort.

Cost: the tool reports $0, so the real cost is the screenshot's: €1.82 → €1.94 of €255 for the four reviews of 8 Dec (about €0.03 each).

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
| 2026-12-13 | #55 head (ad84d34): CLEAN | Mistral Large 4, medium, via the worker | 1 low (Python 3.12 dump string, already on the cleanup list) | 0 | 63,855 | 81.61 s |
| 2026-12-13 | 4b.2 (57178fd), prompt 191,075 bytes | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 91,033 | 286.36 s |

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

- 2026-12-13, shared core 4b.1 (large, lesson validation and command delivery), Codex GPT-6.2 Sol medium per the approved assignment. Codex container checks passed with two platform skips, and 21/21 mutations were killed. Host gate, independent review and lock pending. Relaunched run 12:42:07-12:57:37 UTC, 177,285 tokens, Codex 5h 16% -> 30% used. Owner reported 89% five-hour and 85% weekly remaining at 12:21 UTC.
- 2026-12-13 12:29–12:35 UTC, step 4b.1, Codex GPT-6.2 Sol medium: interrupted: power loss. About 6 minutes of run lost, about 11 counting the restart (to 12:40). Last saved test run 31 passed, 2 failed; no report, mutation score or tokens. Codex 5h 11% → 16% used.
- 2026-12-13, review of the trimmed 4b head e999f35: Vibe mistral-large-4-0 medium, CLEAN, 2 low, both false positives (1 on the fix-rounds guard by builder reading; 1 about a missing Date cell, probed later: false positive), 81,326 tokens, reported cost 0, 226 s, prompt diff 174,925 characters.
