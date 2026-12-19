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
| normal | 24 | 28.86M (n=14) | €5.32 (n=2) | 0.26M (n=10) | 96.9 | 2 (n=23) | 0.4 (n=22) | 5.1 (n=22) |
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
| 2026-12-13 | Step 5 PR 1 (#61) | config and tests, small | Codex gpt-6.2-sol medium (planned: same); smoke turn gpt-6.3-astra high | 1 of 1 | 0 | 59,097 + mutation 64,081 + smoke 1,118 | 19:43-19:52 |
| 2026-12-13 | Step 5 PR 2 (#62), task launcher | host script, large, hard | Codex gpt-6.2-sol medium (planned: same) | 1 of 1 | 2 | 123,610 + mutation 72,215 + fixes 58,594 and 80,643 | 20:45-21:56 |
| 2026-12-16 | Launcher summary fix (#68) | host script and tests, medium | Codex gpt-6.2-sol medium (planned: same) | 1 of 2 (first run: the lock head had no review) | 1 (Codex's own report) | n/a; 5h 0 to 10%, W 22 to 24% | 19:56:30–20:09:30 |
| 2026-12-16 | Dot update | relay message, tiny | Claude Sonnet 5.5, medium (planned: same) | n/a | 0 | n/a | n/a |
| 2026-12-17 | Gate docs-list PR (#70) | host scripts, rules and tests, large | Codex gpt-6.2-sol medium (planned: same); builder fixture fix | 1 of 2 (first run: owner command install pending) | 1 (test fixture) | n/a | n/a |
| 2026-12-17 | Hook round 4, code (Sol against Astra) | safety hook and tests, hard | Codex gpt-6.2-sol medium (planned: same) | pre-review; review clean; own mutation score 90.5% claimed, builder measured 210/270 (77.8%) | 4th round (owner) | n/a; 5h 0 to 18%, W 29 to 32% | 07:44–08:04 |
| 2026-12-17 | Hook three fixes (option B), 2c80543 | safety hook and tests, medium | Codex gpt-6.2-sol medium (planned: same); first run stopped on a locked-test conflict (builder's brief) | stopped before gate: builder mutation 234/270 (86.7%), Codex 453/500 raw | 0 | n/a; 5h 0% at both launches, W 35% | 15:17–15:50 |
| 2026-12-17 | Hook three fixes, tests-only round, 9c179a9 | tests, small | Codex gpt-6.2-sol medium (planned: same) | pre-review; 247/270 (91.5%), builder same on the same mutants | 1 (owner) | n/a; 5h 15% -> 31%, W 37 -> 39% (includes the check) | n/a |
| 2026-12-17 | Hook three fixes, independent check | check of the change, medium | Codex gpt-6.3-astra medium (planned: same) | FAIL: 5 unintended allowance classes, all in the chain fix; no locked refusal flipped | 0 | n/a | n/a |
| 2026-12-17 | Hook two fixes (chain change removed), bdc09ec, night run | safety hook and tests, small | Codex gpt-6.2-sol medium (planned: same) | pre-review; tests and rehearsal pass; 104/114 (91.2%), builder same | 0 (the night run's removal of the chain change) | n/a; 5h 0 to 12% with the check, W 40 to 42% | 22:25-22:40 |
| 2026-12-17 | Hook two fixes, independent check | check of the change, medium | Codex gpt-6.3-astra medium (planned: same) | FAIL: 1 unintended allowance (leading no-break space or CR before the prepare command); no locked refusal flipped | 0 | n/a | about 23:05-23:09 |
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
| 2026-12-17 | Hook two fixes (bdc09ec) | Mistral Large 4, medium, via the worker | 2 low (parity test compares the installed hook with itself by default; plain `git mv` accepts another locked name, unchanged line); missed Astra's allowance | 0 | 54,342 | n/a (208.2 s) |

Scorecard note (owner, 17 Dec): on hook round 4, Astra caught 20 writes into protected folders that Vibe missed. On the three fixes Sol reported 90.6% (453/500) on its own set and the builder got 86.7% (234/270) on theirs, unchanged with the locked tests: the builder's brief gave no mutant set or test set, so Sol wrote its own harness. From this round the brief carries the builder's script; permanent in step 5 PR 4. Astra then found 5 newly allowed write classes in the three fixes that Vibe (2 clean reviews) and a 91.5% mutation score both missed.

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





- 2026-12-15, PR 3 (#64) approved lock-gate helper, hard, Codex gpt-6.2-sol medium: code 13 min, fix round 1 3 min, mutation check 25 min (160 mutations, 52 real gaps), fix round 2 8 min; tokens not reported by the launcher (n/a); gate PASS on first full run; 2 fix rounds; planned and actual models matched.
- 2026-12-15, reviews of PR 3: Vibe mistral-large-4-0 medium on a7bdf65, 6d44d2b and 8ce589e, all CLEAN, no findings, 0 false positives; the one real scope problem (gate edit) was caught by the builder before review.
- 2026-12-15, capacity: label `tight: Claude`; Claude week 76 to 77% (session 10 to 23%), pause line raised to 92% until the Wed 16 Dec 20:00 reset, then 85%; Codex 5h 0 to 22%, week 41 then 3% after its reset.
- 2026-12-15, Obsidian dashboard (#66), extra, hard, Codex gpt-6.2-sol medium: code and one fix round (mutation check 231 of 379 killed, 144 real gaps, all killed in round 1); tokens n/a; gate PASS on 9164dfc (Windows 1842, Linux 1869); Vibe mistral-large-4-0 medium clean on 3 heads (3 low findings, read caps and vault containment, real). Planned and actual models matched.
- 2026-12-15 to 16, guard hook fix (stopped, no PR), hard, Codex gpt-6.2-sol medium: first launch stopped by me after about 5 min (brief wording), then code plus 3 rounds (round 3 tests only, owner exception); Vibe found 2 high in round 1 and 1 medium plus 2 low in round 2 (all real, 0 false positives), timed out twice on a 2,177-line diff; independent mutation check 197 of 260 (55 real gaps); the fresh check failed twice ("turn failed", about 19 points of the 5-hour window) and is moved to Astra medium (owner's OK needed) for the Sol-vs-Astra row.
- 2026-12-16, capacity: label `tight: Claude`; Claude week 80 to 91% (session 53% at last reading, pause line 92% until Wed 20:00); Codex 5h 78% used, week 22% (after the dashboard and hook runs).
- 2026-12-16, capacity: label `tight: Claude` until the 20:00 reset (week 96 to 97%), then green with no fresh Claude reading; Codex 5h 0 to 11%, week 22 to 24%; Vibe 2% of its month; no paid fallback (monthly cap reached).
- 2026-12-17, capacity: label `normal`; Claude week 2% at the last reading; Codex 5h 12%, week 42% at the end; no paid fallback.
| 2026-12-18 | Session state PR 1: state file, launcher locked-test check, relay count | host scripts with tests, medium | Codex gpt-6.2-sol medium (planned: same), 3 runs (1 stopped on my brief) | built; 20+ proposed cases, 766 container tests passed | 0 (+1 mutation round) | n/a | about 6 + 3 min |
| 2026-12-18 | Session state PR 1, mutation check | check of tests, hard | Codex gpt-6.2-sol medium (planned: same) | 65/128 to 127/128, 1 equivalent | 1 | n/a | about 13 min |
| 2026-12-18 | Session state PR 1, reviews | review of the final head | Vibe Mistral Large 4 medium (first run cut off, retry clean, 0 findings); Codex gpt-6.3-astra medium | Astra FAIL: 8 findings (3 high) the review and mutation missed | 0 | n/a; Codex 5h 24 to 41% over the day | Astra about 10 min |
| 2026-12-18 | Session state PR 1 rounds 3, fix4, fix5 (3 runs) and Astra checks | host scripts with tests, hard | Codex gpt-6.2-sol high then medium (planned: medium); gpt-6.3-astra medium for 2 independent checks | run 1 stopped on a conflict in my brief, run 2 the same; fix5 passed; Astra FAIL 9 on 59bc41a | 4 corrective steps | n/a; Codex 5h 27 to 72% over the afternoon | owner parked PR 1 |
- 2026-12-18 22:19-22:24 UTC, harvest archive fix (#77), small host-script fix with tests | Codex GPT-6.2 Sol medium (planned: same) | 7 tests, 12/12 mutants, 0 fix rounds; Vibe Mistral Large 4 clean, 0 findings; gate pass | Codex 5h 0 to about 10%
- 2026-12-18 L1a quick check (#78), new host script with tests | Codex GPT-6.2 Sol medium; 1 tests-only mutation round (89/89), then fix round 1 (brief cause: no timeouts, no secret-file rule; 24/24 mutants) on the same model and effort | Vibe clean x2 (5 and 3 lows, none real after the fix); gate pass x2; the first launch of fix round 1 was refused because a merge moved github/master (rebase, then relaunch) | Codex 5h 0 to 22%, week 58 to 62%
- 2026-12-18 review of #77 and #78 heads: Vibe Mistral Large 4 medium, 3 reviews, 0 findings above low, 8 lows (1 real: no child timeout, fixed in round 1; the rest deferred to 24 Dec (`docs/learning/deferred-lows.md`)) | no Astra (no hook, gate or lock file)
- 2026-12-19 nightly review fix (L2 part 1), host script change with tests | Codex GPT-6.2 Sol medium; launch 1 stopped on a stop line in my brief (brief cause, about 1 min, nothing written), a same-name relaunch was silently skipped by the launcher, launch 3 built it (103 nightly cases, 31/31 mutants), then 1 fix round for the lost crash traceback (work cause) | Vibe Mistral Large 4 clean on 3 heads (one retry after "Host check unavailable"); gate fails only on the 3 old locked nightly files (21 of 21 per half) until their replacement lock | no Astra (no hook, gate or lock file)
- 2026-12-19 USAGE unknown cells (#81), host script with tests | Codex GPT-6.2 Sol medium; launch 1 stopped on a locked test my brief missed (My minutes), launch 2 built it (10 tests, 28/28 mutants, 4 columns) | Vibe clean no findings, gate pass | no Astra
- 2026-12-19 review of the #81 head and the nightly-fix heads: Vibe Mistral Large 4 medium, 0 findings above low (lows: crash traceback dropped (fixed), date-dependent tests (false positive), generated digest header)
