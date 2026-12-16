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
| 2026-12-13 | Step 5 design (#60) | design, large | Codex gpt-6.2-astra high (planned gpt-6.3-astra, refused by CLI 0.174.0), revision gpt-6.2-sol medium; Claude Sonnet 5.5 medium builder | 1 of 1 | 0 | 101,262 + 67,515; builder 120,489 | 18:54-19:26 |
| 2026-12-13 | Step 5 PR 1 (#61) | config and tests, small | Codex gpt-6.2-sol medium (planned: same); smoke turn gpt-6.3-astra high | 1 of 1 | 0 | 59,097 + mutation 64,081 + smoke 1,118 | 19:43-19:52 |
| 2026-12-13 | Step 5 PR 2 (#62), task launcher | host script, large, hard | Codex gpt-6.2-sol medium (planned: same) | 1 of 1 | 2 | 123,610 + mutation 72,215 + fixes 58,594 and 80,643 | 20:45-21:56 |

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
| 2026-12-13 | #60 and #61 heads (7 reviews) | Vibe mistral-large-4-0 medium | 2 lows on ea25ab6, both real; rest clean; 0 false positives | $0 reported; tokens not read for #61 |
| 2026-12-13 | #62: 3fe8b70, 627128b, 254f5e1, cb6a281 (5 runs) | Vibe mistral-large-4-0 medium | 0 real; 2 false-positive mediums on 627128b; 1 run interrupted with no verdict, retry clean; missed the stuck-launcher bug | $0 reported; 47,124 and 56,919 tokens |

## Review size and time per PR

Hook (owner, 12 Dec). Recorded: one row per review, from `runs/host/<sha>/review.json` and the diff against `github/master`. Measured: bytes against the 200,000 cap, seconds against the 300 s limit. Reviewed at `/end-session` and in Dot's 5-day review: raise the warning level (150,000 bytes) or split earlier from the data. Reverted: drop this section and the warning.

| Date | PR, head | Diff bytes | Review seconds | Tokens |
|------|----------|------------|----------------|--------|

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
