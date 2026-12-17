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
| normal | 19 | 30.72M (n=11) | €5.32 (n=2) | 0.26M (n=10) | 118.4 | 2.2 (n=18) | 0.4 (n=17) | 5.8 (n=17) |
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


## Tasks

One row per task, every model (user, 8 Dec). After 5 tasks of a type, propose the cheapest model+effort that still passes; step back up if fix rounds rise. Capacity routing uses these rows for fit estimates.

Tokens are the figure the tool itself reports (Codex "tokens used", cached input not counted; Vibe `total_tokens`); times are measured, UTC. A figure nobody reported is written `n/a`, never estimated.

| Date | Task | Type, size | Model, effort | Gate passes | Fix rounds | Tokens or % | Start–end (UTC) |
|------|------|------------|---------------|-------------|------------|-------------|------|
| 2026-12-13 | Step 4b.2: harvest, alarms, gate lesson enforcement, evidence re-verification | implementation and tests, large | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 503 passed, 3 skipped; 46/46 mutations killed | 0; one builder wording fix | 187,883; 5h 32% -> 52% | 13:33:59–13:54:01 |
| 2026-12-13 | PR #55 (4b.1): full gate on ad84d34 PASS (win 1371/0/44, linux 1393/0/22, CORE PASS), run by the owner because the guard refused the builder's command | gate, small | Claude Sonnet 5.5 medium (PR), owner (gate) | PASS | 0 | n/a | n/a |
| 2026-12-13 | 4b.2 follow-up: reworded lessons need evidence; PR number on every usage row | implementation and tests, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 172 passed, 2 skipped, plus 78 locked; 14/14 mutations killed | 0 | 74,982; 5h 52% -> 57% | 14:26:38–14:32:22 |
| 2026-12-13 | 4b.2: a removed lesson needs a retire record; new cases in their own test file | fix and tests, small | Codex GPT-6.2 Sol, medium (planned: same) | pre-review; container 186 passed, 2 skipped; 11/11 mutations killed | 0 | 198,611; 5h 57% -> 67% | 14:50:07–15:05:10 |
| 2026-12-13 | Step 5 design (#60) | design, large | Codex gpt-6.2-astra high (planned gpt-6.3-astra, refused by CLI 0.174.0), revision gpt-6.2-sol medium; Claude Sonnet 5.5 medium builder | 1 of 1 | 0 | 101,262 + 67,515; builder 120,489 | 18:54-19:26 |
| 2026-12-13 | Step 5 PR 1 (#61) | config and tests, small | Codex gpt-6.2-sol medium (planned: same); smoke turn gpt-6.3-astra high | 1 of 1 | 0 | 59,097 + mutation 64,081 + smoke 1,118 | 19:43-19:52 |
| 2026-12-13 | Step 5 PR 2 (#62), task launcher | host script, large, hard | Codex gpt-6.2-sol medium (planned: same) | 1 of 1 | 2 | 123,610 + mutation 72,215 + fixes 58,594 and 80,643 | 20:45-21:56 |
| 2026-12-16 | Launcher summary fix (#68) | host script and tests, medium | Codex gpt-6.2-sol medium (planned: same) | 1 of 2 (first run: the lock head had no review) | 1 (Codex's own report) | n/a; 5h 0 to 10%, W 22 to 24% | 19:56:30–20:09:30 |
| 2026-12-16 | Dot update | relay message, tiny | Claude Sonnet 5.5, medium (planned: same) | n/a | 0 | n/a | n/a |
| 2026-12-17 | Gate docs-list PR (#70) | host scripts, rules and tests, large | Codex gpt-6.2-sol medium (planned: same); builder fixture fix | 1 of 2 (first run: owner command install pending) | 1 (test fixture) | n/a | n/a |
| 2026-12-17 | Hook round 4, code (Sol against Astra) | safety hook and tests, hard | Codex gpt-6.2-sol medium (planned: same) | pre-review; review clean; own mutation score 90.5% claimed, builder measured 210/270 (77.8%) | 4th round (owner) | n/a; 5h 0 to 18%, W 29 to 32% | 07:44–08:04 |
| 2026-12-17 | Hook three fixes (option B), 2c80543 | safety hook and tests, medium | Codex gpt-6.2-sol medium (planned: same); first run stopped on a locked-test conflict (builder's brief) | stopped before gate: builder mutation 234/270 (86.7%), Codex 453/500 raw | 0 | n/a; 5h 0% at both launches, W 35% | 15:17–15:50 |
| 2026-12-17 | Hook round 4, independent check (Sol against Astra) | check of tests and rule, hard | Codex gpt-6.3-astra medium (planned: same) | n/a; found 78 test gaps and 20 writes the round 3 hook refused; 416/506 (82.2%) | 0 | n/a; 5h 18 to 32%, W 32 to 35% | 08:07–08:20 |

## Reviews

One row per review (user, 8 Dec). Large 4 stays the default; after 5 reviews, propose trying a Flash model on small diffs.

Record the Vibe effort reported for each review alongside its model. Use `n/a` when the review does not report it. The owner's Windows Vibe 3.2.0 interactive login probe displayed Mistral Large 4 at medium effort. The two timed-out headless reviews did not record effort.

Cost: the tool reports $0, so the real cost is the screenshot's: €1.82 → €1.94 of €255 for the four reviews of 8 Dec (about €0.03 each).

| Date | Diff | Reviewer model and effort | Real findings | False positives | Tokens | Start–end (UTC) |
|------|------|----------------|---------------|-----------------|--------|------|
| 2026-12-13 | #55 head (ad84d34): CLEAN | Mistral Large 4, medium, via the worker | 1 low (Python 3.12 dump string, already on the cleanup list) | 0 | 63,855 | 81.61 s |
| 2026-12-13 | 4b.2 (57178fd), prompt 191,075 bytes | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 91,033 | 286.36 s |
| 2026-12-13 | #60 and #61 heads (7 reviews) | Vibe mistral-large-4-0 medium | 2 lows on ea25ab6, both real; rest clean; 0 false positives | $0 reported; tokens not read for #61 |
| 2026-12-13 | #62: 3fe8b70, 627128b, 254f5e1, cb6a281 (5 runs) | Vibe mistral-large-4-0 medium | 0 real; 2 false-positive mediums on 627128b; 1 run interrupted with no verdict, retry clean; missed the stuck-launcher bug | $0 reported; 47,124 and 56,919 tokens |
| 2026-12-16 | #68 code head (82c0607) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 49,749 | n/a (136.01 s) |
| 2026-12-16 | #68 lock head (f2b1427) | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS) | 0 | 41,900 | n/a (171.66 s) |
| 2026-12-16 | Gate docs-list head (5af87e6) | Mistral Large 4, medium, via the worker | 0 | 1 low, false alarm: said the roadmap format test cannot see duplicate ids; `roadmap_nodes` refuses them before the comparison (confirmed by running it) | n/a | n/a |
| 2026-12-16 | Gate docs-list lock head (a2b5d1e) | Mistral Large 4, medium, via the worker | 0 | 1 low, false alarm: said `--accept-finding` without `--full` skips the review check; that combination is refused before anything runs | n/a | n/a |
| 2026-12-17 | Gate docs-list head after command install (e717c8a) | Mistral Large 4, medium, via the worker | 0 | 1 medium, false alarm: said locked tests were written directly; a2b5d1e moves two byte-identical from `checks/proposed/` and replaces the third from there, with the owner's OK. 1 low, false alarm: said docs-only counts ignored `runs/` files; `git status` does not list ignored files and `/runs/` is ignored | n/a | n/a |
| 2026-12-17 | Hook round 4 head (eb16a00), 2,613 added lines | Mistral Large 4, medium, via the worker | 0 (NO FINDINGS); missed the newly allowed writes Astra found | 0 | 62,862 | n/a (152.19 s) |
| 2026-12-17 | Hook three fixes (2c80543) | Mistral Large 4, medium, via the worker | 1 low, pre-existing (`vibe config` exemption, unchanged line) | 0 | n/a | n/a |

Scorecard note (owner, 17 Dec): on hook round 4, Astra caught 20 writes into protected folders that Vibe missed. On the three fixes Sol reported 90.6% (453/500) on its own set and the builder got 86.7% (234/270) on theirs, unchanged with the locked tests: the builder's brief gave no mutant set or test set, so Sol wrote its own harness. From this round the brief carries the builder's script; permanent in step 5 PR 4.

## Review size and time per PR

Hook (owner, 12 Dec). Recorded: one row per review, from `runs/host/<sha>/review.json` and the diff against `github/master`. Measured: bytes against the 200,000 cap, seconds against the 300 s limit. Reviewed at `/end-session` and in Dot's 5-day review: raise the warning level (150,000 bytes) or split earlier from the data. Reverted: drop this section and the warning.

| Date | PR, head | Diff bytes | Review seconds | Tokens |
|------|----------|------------|----------------|--------|
| 2026-12-16 | #68, 82c0607 | 84,643 | 136.01 | 49,749 |
| 2026-12-16 | #68, f2b1427 | 48,578 | 171.66 | 41,900 |

## Orchestrator pilot

One line per session (PLAN point 47a): date; orchestrator; PR; gate passes/fails; fix rounds; cost; the user's manual steps for that PR.

## Pilot part cap

One line per part (cap 250k Codex+Vibe tokens, cached input not counted): part; actual; cap.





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
- 2026-12-15, PR 3 (#64) approved lock-gate helper, hard, Codex gpt-6.2-sol medium: code 13 min, fix round 1 3 min, mutation check 25 min (160 mutations, 52 real gaps), fix round 2 8 min; tokens not reported by the launcher (n/a); gate PASS on first full run; 2 fix rounds; planned and actual models matched.
- 2026-12-15, reviews of PR 3: Vibe mistral-large-4-0 medium on a7bdf65, 6d44d2b and 8ce589e, all CLEAN, no findings, 0 false positives; the one real scope problem (gate edit) was caught by the builder before review.
- 2026-12-15, capacity: label `tight: Claude`; Claude week 76 to 77% (session 10 to 23%), pause line raised to 92% until the Wed 16 Dec 20:00 reset, then 85%; Codex 5h 0 to 22%, week 41 then 3% after its reset.
- 2026-12-15, Obsidian dashboard (#66), extra, hard, Codex gpt-6.2-sol medium: code and one fix round (mutation check 231 of 379 killed, 144 real gaps, all killed in round 1); tokens n/a; gate PASS on 9164dfc (Windows 1842, Linux 1869); Vibe mistral-large-4-0 medium clean on 3 heads (3 low findings, read caps and vault containment, real). Planned and actual models matched.
- 2026-12-15 to 16, guard hook fix (stopped, no PR), hard, Codex gpt-6.2-sol medium: first launch stopped by me after about 5 min (brief wording), then code plus 3 rounds (round 3 tests only, owner exception); Vibe found 2 high in round 1 and 1 medium plus 2 low in round 2 (all real, 0 false positives), timed out twice on a 2,177-line diff; independent mutation check 197 of 260 (55 real gaps); the fresh check failed twice ("turn failed", about 19 points of the 5-hour window) and is moved to Astra medium (owner's OK needed) for the Sol-vs-Astra row.
- 2026-12-16, capacity: label `tight: Claude`; Claude week 80 to 91% (session 53% at last reading, pause line 92% until Wed 20:00); Codex 5h 78% used, week 22% (after the dashboard and hook runs).
- 2026-12-16, capacity: label `tight: Claude` until the 20:00 reset (week 96 to 97%), then green with no fresh Claude reading; Codex 5h 0 to 11%, week 22 to 24%; Vibe 2% of its month; no paid fallback (monthly cap reached).
