# Usage

One row per PR, appended by /end-session.
Mode records whether the run used `budget` or `normal` mode.
"My minutes" is the user's rough estimate (approvals, copies, checks).
Cell formats (read by `scripts/harvest_check.py`; any other text, empty included, is skipped, never guessed,
and reported once under WAITING FOR YOU): Claude % `S 2→14, W 72→76` (session and weekly, before→after), or
on paid credits `T 139.2M` (total tokens: input, cache write, cache read and output from the session transcript; k or M;
free text such as the euros may follow; token runs are compared only with token runs); Codex % `5h 1→56, W 0→25` (the weekly `W a→b` part is optional, since no alarm reads it; a cell with only a W part is skipped); Fix rounds `c1 2, c2 1` or one number; My minutes one number (`0` if none);
Codex tokens go in the Codex cell as `T 0.43M`; Gate failures (red gate runs, expected ones left out) and Vibe findings
(all severities) are one number per PR, `n/a` if not counted: these feed the mode comparison in `routing.md`;
`n/a` otherwise only in Codex % and Fix rounds (a run without Codex); n/a anywhere else is reported as skipped.
PR trends use completed PRs in log order. Each row dated 2026-12-13 or later needs an explicit `#123` PR id.
If the PR is pending creation, add its number on the same PR branch as soon as it exists. Record the PR's
first full gate outcome as `PASS` or `FAIL`. Leave it empty when unavailable. Retries and Linux-only PARTIAL results
do not establish a first full gate outcome.

In `runs/<run>/summary.md`, add a `### Harvest evidence` section with `First full gate: PASS` or
`First full gate: FAIL` when this run recorded the PR's first full attempt. For a first-attempt pass
with no failures or fix rounds, add `Practice: <short reusable action>` to the same section.
Record measured per-run usage in this section when available:

| Service | Model | Unit | Measured | Window |
|---|---|---|---|---|
| Codex | gpt-6.2-sol | tokens | 430000 | - |
| Codex | gpt-6.2-sol | pp | 10→14 | 5h-20261213T1400 |

Report tokens attributable to the individual run, or a before/after pair in one identified window.
Leave estimates, cumulative snapshots, and measurements crossing a reset out of this table.
Cap: 150 lines.

| Date | Run | Task | Models + effort | Claude % (session, weekly: before → after) | Codex % (5h, weekly) | Fix rounds | Vibe reviews | My minutes | Result | Mode | Gate failures | Vibe findings | PR id | First gate outcome |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-06 | 2026-12-05T1531_mcp-server | PR (c): MVP item 6 MCP server, pilot 2 (#19) | Claude Opus 5.5 high (plan, gate); Codex gpt-6.2-astra high (c1, c2) and medium (their fix rounds), gpt-6.2-sol medium (c3 + fix) | T 139.2M (main session: in 1.5k, cache write 1.47M, cache read 137.1M, out 568k), €4.18 paid credits after the weekly limit ran out | 5h 0→133 (sum of 3 windows: c1 56, c2 ~70 est., c3 7), W ?→44 | c1 2, c2 3, c3 1 | about 15 (diff reviews, re-checks, test reviews) | 600 | Merged 6 Dec; gate Linux 668 / Windows 652; mutation check 6 of 10, cap gaps closed by test_caps.py | normal | n/a | n/a |  |  |
| 2026-12-06 | 2026-12-06T0110_learning-harvest | Learning PR (#21): rebase, shared-file text, Stop hook, token format, lock 5 tests | Claude Opus 5.5 (plan, edits, gate; no subagents) | T 22.0M at 01:42 (in 0.3k, cache write 379k, cache read 21.5M, out 86k), €6.46 paid credits | n/a | 1 | 2 (diff review, re-check) | 40 | Merged 6 Dec; gate Windows 767 / Linux 783; mutation check 10 of 10 | normal | n/a | n/a |  |  |
| 2026-12-06 | 2026-12-06T1050_budget-cleanup | PR #23: budget mode, split then route, start cap 20k, nightly tree kill, newline gate check, mutation check before lock; 3 tests locked | Claude Sonnet 5.5 medium (orchestrate, gate; budget mode); Codex gpt-6.2-astra high (hard part), astra medium (2 code fix rounds), gpt-6.2-sol medium (easy part, gate warnings, mutation check, mutation fix) | T 18.2M (in 316, cache write 793k, cache read 17.35M, out 78k; at the start of end-session), €9.42 paid credits (20 bought, 10.58 left) | 5h 0→55, W 44→52, T 0.43M (about) | c1 2, c2 1 | 2 | 120 | Merged 6 Dec (PR #23); gate Windows 834 / Linux 849; mutation check 24/33 → 31/33 | budget | n/a | n/a |  |  |
| 2026-12-06 | 2026-12-06T1817_nightly-medium-cap | PR #26: nightly medium cap, newline fixes, mode comparison, replay candidates, mode-switch proposal; 3 test files locked | Claude Sonnet 5.5 (orchestrate, docs, gate; budget mode); Codex gpt-6.2-sol medium (code, tests, mutation checks), low (style fix) | T 7.1M, €5.86 paid credits (10.58 → 4.72 left) | 5h 0→10, W 52→54, T 0.19M | c1 2, c2 3 | 4 | 120 | Merged 6 Dec (PR #26); gate Linux 864 / Windows 849; mutation checks 10/10 and 17/17 | budget | 2 | 3 |  |  |
| 2026-12-07 | 2026-12-07T2000_usage-script | PR #29: usage file, usage-check rule, rules for all models; 1 test locked | Claude Sonnet 5.5 (orchestrate; budget mode); Codex gpt-6.2-sol medium | T 7.1M (approx. share), about €5.9 paid credits | 5h 0→7, W 54→55, T 0.08M | 1 | 1 | 100 | Merged (#29); gate Linux 913 / Windows 898; mutation check 25/25 | budget | 0 | 5 |  |  |
| 2026-12-07 | 2026-12-07T2045_capacity-routing | PR #30: capacity routing, docs only | Claude Sonnet 5.5 (orchestrate; budget mode); Codex gpt-6.2-sol medium | T 4.0M (approx. share), about €3.4 paid credits | n/a | 1 | 1 | 60 | Merged (#30) | budget | 0 | 6 |  |  |
| 2026-12-07 | 2026-12-07T2110_nightly-parts | PR C: nightly per-part progress and timeout log; Obsidian vault; 2 tests locked | Claude Sonnet 5.5 (orchestrate; budget mode); Codex gpt-6.2-sol medium | T 8.1M (approx. share), about €6.6 paid credits | 5h 7→20, W 55→57, T 0.19M | 1 | 2 | 110 | Pushed; gate Linux 934 / Windows 919; mutation checks 12/12 and 8/8 | budget | 1 | 6 |  |  |
| 2026-12-07 | 2026-12-07T2250_pilot-session-host | Orchestrator pilot: plan, approval, part 1 (session_host), 1 test locked | Claude Sonnet 5.5 (orchestrate; low: Claude); Codex gpt-6.2-astra high (plan, build), gpt-6.2-sol medium (fixes, mutation) | T 10.2M, about €5 paid credits | 5h 20→64, W 57→64, T 0.25M | 2 | 2 | 60 | Pushed, no PR; Windows 919, new test 40 on Linux; mutation 14/14 | budget | 0 | 8 |  |  |
| 2026-12-08 | 2026-12-08T0108_pilot-host-publish | Orchestrator pilot parts 2 and 3 (host gate and review, publish script); 2 tests locked; model tracking | Claude Sonnet 5.5 (orchestrate; low: Claude); Codex gpt-6.2-astra medium (builds), gpt-6.2-sol medium (fixes, tests, mutation) | T 10.5M, about €6.63 paid credits (planning chat included) | 5h 0→65, W 64→74, T 0.37M | 3 | 5 | n/a | PR open; Windows 1021; Linux gate pass; mutation 20/20 | budget | 0 | 8 |  |  |
| 2026-12-09 | 2026-12-09T2100_gate-timeout | #35 pilot closeout and session plan; #36 gate deadlines, parser formats, worker_review in repo, nightly diagnosis | Claude Sonnet 5.5 (planned Opus; plan, code, gate); Vibe Mistral Large 4 (reviews) | S 7→30, W 1→5 | n/a | 6 | 9 | 140 | Merged (#35, #36) | normal | 1 | 25 |  |  |
| 2026-12-10 | 2026-12-09T2356_t3-claude-task-usage | T3 (#38): review prose fail-closed, claude_task_usage.py, spend cap not red, status-only closeout exemption, every-surface rule | Claude Opus 5.5 medium (plan, code, gate); Vibe Mistral Large 4 medium (2 reviews) | S 30→50, W 5→8 | n/a | 1 | 2 | 40 | Merged (#38); gate Windows 1049 / Linux 1074 | normal | 0 | 4 |  |  |
| 2026-12-10 | 2026-12-10T1820_mutation-locks | #40: mutation check (33/50 → 50/50) and 6 locks; session findings | Claude Opus 5.5 medium (orchestrate, gate); Codex gpt-6.2-sol medium (check, fix round); Vibe Mistral Large 4 medium (1 review) | S 11→16, W 13→17 (whole session, 3 runs) | 5h 0→10, W 0→2, T 0.12M | 1 | 1 | 30 | Merged (#40); gate Windows 1125 / Linux 1150 | normal | 0 | 1 |  |  |
| 2026-12-10 | 2026-12-10T1905_host-tools | #41: standard host tools (PLAN 54), Stop hook receipt, 2 locks | Claude Opus 5.5 medium (orchestrate, docs, gate); Codex gpt-6.2-astra high (spec, tests), gpt-6.2-sol medium (code, mutation, fix); Vibe Mistral Large 4 medium (3 reviews) | see the row above | 5h 10→59, W 2→9, T 0.29M | 1 | 3 | 50 | Merged (#41); GATE PASS Windows 1172 / Linux 1197 | normal | 0 | 4 |  |  |
| 2026-12-10 | 2026-12-10T1950_skill-review-gate | #42: `/review-gate` skill; PR (d) plan | Claude Opus 5.5 medium (write, gate); Vibe Mistral Large 4 medium (1 review) | see the first row | n/a | 0 | 1 | 10 | Merged (#42); GATE PASS with receipt | normal | 0 | 1 |  |  |
| 2026-12-10 | 2026-12-10T2028_pr-d | #44 PR (d): api service, PgRunStore, per-repo lock (spec-free baseline), AGENTS.md refusal, api-test; 7 locks (MVP item 7) | Claude Opus 5.5 high (code, tests, gate); Codex gpt-6.2-sol medium (mutation check, 2 runs); Vibe Mistral Large 4 medium (3 reviews) | S 34→80, W 20→26 | 5h 59→65, W 9→10, T 0.10M | 2 | 3 | 110 | Merged (#44); GATE PASS Windows 1221 / Linux 1248; mutation 24/40, 15 gaps closed by Claude | normal | 0 | 4 |  |  |
| 2026-12-12 | 2026-12-12T1715_step-4a | Step 4a shared core, #48 to #52 | Claude Sonnet 5.5 medium (builder); Codex gpt-6.3-astra high (design), gpt-6.2-sol medium (6 phase runs); Vibe Mistral Large 4 medium (17 reviews) | W 41→50; T 52.1M (whole session, transcript) | 5h 0→79 (two windows, lower bound), W ?→13 | 5 | 17 | 360 | Merged (#48 to #52); GATE PASS c5fae71 Windows 1327 / Linux 1353 | normal | 4 | 28 |  |  |
| 2026-12-13 | 2026-12-13T1046_codex-container-checks | #54: offline pytest and Ruff in the Codex container | Claude Sonnet 5.5 medium (plan, gate); Codex gpt-6.2-sol medium (code, mutation); Vibe Mistral Large 4 medium (5 reviews) | T 26.4M (session e96f70df, transcript) | 5h 0→11, W 13→15, T 0.21M | 4 | 5 | 120 | Merged (#54); GATE PASS aba239a Windows 1336 / Linux 1358 | normal | 2 | 2 | #54 | FAIL |
| 2026-12-13 | 2026-12-13T1229_shared-core-4b1 | #55: tagged lessons with a closeout check (4b.1) | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium (code, fix); Vibe Mistral Large 4 medium (4 reviews, 1 interrupted) | T 24.0M (to the #55 merge) | 5h 11→32, T 0.21M | 1 | 4 | 60 | Merged (#55); GATE PASS ad84d34 Windows 1371 / Linux 1393 | normal | 0 | 5 | #55 | PASS |
| 2026-12-13 | 2026-12-13T1540_guide-rename | #56: guide rename, directory-rename detection off, owner-only Claude project files | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium (code, mutation, fixes); Vibe Mistral Large 4 medium (3 reviews) | T 30.0M (to the #56 merge) | 5h 0→22, T 0.34M | 2 | 3 | 100 | Merged (#56); GATE PASS 7c5285d Windows 1403 / Linux 1425 | normal | 0 | 7 | #56 | PASS |
| 2026-12-13 | 2026-12-13T1333_shared-core-4b2 | #57: step 4b.2 and 4b.3, lessons verified at the gate and the wider harvest | Claude Sonnet 5.5 medium (builder, fix round 2); Codex gpt-6.2-sol medium (5 runs); Vibe Mistral Large 4 medium (5 reviews) | T 15.7M (to the #57 merge) | 5h 0→49, T 0.71M | 2 | 5 | 150 | Merged (#57); GATE PASS 12ac454 Windows 1468 / Linux 1490 | normal | 0 | 6 | #57 | PASS |
| 2026-12-13 | 2026-12-13T1830_records | #58: records, autonomy and fix-round rules | Claude Sonnet 5.5 medium (write, gate); Vibe Mistral Large 4 medium (1 review) | T 3.6M (to the closeout start) | n/a | n/a | 1 | 20 | Merged (#58); GATE PASS de42d1a Windows 1468 / Linux 1490 | normal | 0 | 0 | #58 | PASS |
| 2026-12-13 | 2026-12-13T1900_step5-design | #60: step 5 failover design | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-astra high (design), gpt-6.2-sol medium (revision); Vibe Mistral Large 4 medium (2 reviews) | W 67→69, T 4.9M | 5h 29→61 used, W 29→34, T 0.17M | 0 | 2 | 45 | Merged (#60); gate PASS | normal | 0 | 0 | #60 | PASS |
| 2026-12-13 | 2026-12-13T1945_step5-pr1 | #61: Codex CLI 0.177.4, inert compose settings, rule 11 wording; 2 locks | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium (code, mutation); Vibe Mistral Large 4 medium (5 reviews) | S 0→3, W 69→71 | 5h 61→70, W 34→35, T 0.12M | 0 | 5 | 30 | Merged (#61); GATE PASS 8bad608 Windows 1475 / Linux 1496 | normal | 0 | 2 | #61 | PASS |
| 2026-12-13 | 2026-12-13T2055_step5-pr2 | #62: bounded Codex task launcher with recovery; 2 locks | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium (code, mutation, 2 fix rounds); Vibe Mistral Large 4 medium (5 reviews, 1 interrupted) | W 71→72, T 9.8M | 5h 0→23 (new window), W 35→41, T 0.34M | 2 | 5 | 15 | Merged (#62); GATE PASS cb6a281 Windows 1581 / Linux 1602 | normal | 0 | 2 | #62 | PASS |
| 2026-12-15 | 2026-12-15T1800_step5-pr3 | #64: approved lock-gate helper, regenerated /review-gate; 1 lock, owner install via migrate_shared_core.ps1 | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium (code, 2 fix rounds, mutation check); Vibe Mistral Large 4 medium (3 reviews) | S 10→23, W 76→77, T 10.2M | 5h 0→22, T n/a | 2 | 3 | 90 | Merged (#64); GATE PASS 8ce589e Windows 1673 / Linux 1694 | normal | 0 | 0 | #64 | PASS |
| 2026-12-16 | 2026-12-15T2200_obsidian-dashboard | #66: Obsidian dashboard (extra) merged; guard-hook fix stopped at 2a01181 (no PR, not installed); launcher brief written | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium (dashboard code and fix round, hook code and 3 rounds, mutation checks); Vibe Mistral Large 4 medium (6 reviews, 2 timeouts) | S 42→53, W 80→91, T n/a | 5h 22→78, W 3→22, T n/a | 4 | 6 | 240 | Merged (#66); GATE PASS 9164dfc Windows 1842 / Linux 1869; hook PR stopped by the owner | normal | 0 | 8 | #66 | PASS |
| 2026-12-16 | 2026-12-16T1956_launcher-summary | #68: launcher summary fix (and the Dot update) | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium; Vibe Mistral Large 4 medium (2 reviews) | T 20.8M | 5h 0→10, W 22→24 | 1 | 2 | 20 | Merged (#68) | normal | 1 | 0 | #68 | FAIL |
| 2026-12-17 | 2026-12-16T2040_gate-docs-list | #70: docs-only gate scope, roadmap format test, review reuse (and #69 records) | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium; Vibe Mistral Large 4 medium (3 reviews) | T 13.7M | n/a | 1 | 3 | 45 | Merged (#70); GATE PASS e717c8a Windows 1999 / Linux 2031 | normal | 1 | 4 | #70 | FAIL |
| 2026-12-17 | 2026-12-18T0025_guard-two-fixes | #72: records (and #71); guard hook rounds, all dropped | Claude Sonnet 5.5 medium (builder); Codex gpt-6.2-sol medium, gpt-6.3-astra medium (checks); Vibe Mistral Large 4 medium | T 31.7M | 5h 0→12, W 29→42 | 4 | 5 | 10 | PR #72 open; GATE PASS def33b0 | normal | 0 | 2 | #72 | PASS |
| 2026-12-18 | 2026-12-18T2219_harvest-archive | #77: archived alarms and findings read by harvest_check | Claude Sonnet 5.5 medium (builder, gate); Codex gpt-6.2-sol medium (code, mutation); Vibe Mistral Large 4 medium (1 review) | unknown | 5h 0→10, W 58→60 | 0 | 1 | unknown | PR #77 open; GATE PASS 59ecb5c Windows 1999 / Linux 2031 | normal | 0 | 0 | #77 | PASS |
| 2026-12-18 | 2026-12-18T2230_quick-check | #78: quick_check.py, change-based quick check and measured stage times | Claude Sonnet 5.5 medium (builder, gate); Codex gpt-6.2-sol medium (code, mutation, fix round 1); Vibe Mistral Large 4 medium (2 reviews) | unknown | 5h 10→22, W 60→62 | 1 | 2 | unknown | PR #78 open; GATE PASS e3513ab Windows 1999 / Linux 2031 | normal | 0 | 8 | #78 | PASS |

## Sessions

One row per session: the starting token overhead noted by /start-session (the user's `/context` total, or "est." from the auto-loaded files). `harvest_check` alarms over 20,000 tokens, counting only our part (memory, skills, MCP, agents), not the fixed Claude Code part (PLAN point 31); rows before 6 Dec are totals (about 52k).

| Date | Session | Starting overhead (tokens) | Source |
|------|---------|----------------------------|--------|
| 2026-12-05 | 6ddb2915 (PR (c)) | 52,083 | transcript: first call's input + cache tokens |
| 2026-12-06 | 8890d52f (learning PR) | 52,285 | transcript: first call's input + cache tokens |
| 2026-12-06 | 6a3fb3d3 (budget-mode cleanup, PR #23) | 15,000 | user's `/context`: total 60.9k, fixed part about 32k, ours about 15k (memory 3.4k, skills 9.9k, MCP 1.5k, agents 0.2k) |
| 2026-12-06 | c9f90899 (nightly cap and mode comparison, PR #26) | 3,100 | est.: auto-loaded files, characters / 4 |
| 2026-12-07 | f284b811 (PRs #29, #30, nightly) | 3,200 | est.: auto-loaded files, characters / 4 |
| 2026-12-08 | 8e216d12 (pilot parts 2 and 3) | 3,600 | est.: auto-loaded files, characters / 4 |
| 2026-12-08 | 01a254d4 (pilot leftovers) | 4,900 | est.: loaded project prompt and memory, characters / 4 |
| 2026-12-08 | 2026-12-08T1136_pilot-resume | 4,260 | est.: AGENTS.md, Codex expertise and startup prompt, characters / 4. No project skills, exposed MCP server tools or subagents |
| 2026-12-09 | 2026-12-09T2100_gate-timeout | 5,200 | est.: auto-loaded files, characters / 4 |
| 2026-12-10 | 2026-12-09T2356_t3-claude-task-usage | 4,100 | est.: auto-loaded files |
| 2026-12-10 | 1b39d9d8 (locks, host tools, skill) | 4,400 | est.: auto-loaded files, characters / 4 |
| 2026-12-10 | 784adf3c (PR (d)) | 4,600 | est.: auto-loaded files, characters / 4 |
| 2026-12-12 | fdc53996 (step 4a) | 5,111 | est.: auto-loaded files at closeout, characters / 4 |
| 2026-12-13 | 2a4dc946 (#55 to #58) | 6,800 | est.: auto-loaded files at closeout, characters / 4 |
| 2026-12-13 | 163fa310 (#62 and closeout) | 7,150 | est.: auto-loaded files, characters / 4 |
| 2026-12-15 | 6b16ef3 (#64 and closeout) | 6,300 | est.: auto-loaded files, characters / 4 |
| 2026-12-16 | 34464df (#66 and closeout) | 6,500 | est.: auto-loaded files, characters / 4 |
| 2026-12-17 | 022d2146 (#68 to #72) | 6,100 | est.: auto-loaded files, characters / 4 |
| 2026-12-18 | ee920231 (session state PR 1, not pushed) | 6,200 | est.: auto-loaded files, characters / 4 |

Claude paid credits (6 Dec): the first €20 is spent (last €9.36 = the 5/6 Dec end-session and the 6 Dec start); a second €20 bought, €19.91 left at the start of the budget-mode session. Weekly 100%, session 0% at its start.

## Codex-led task counts

Before a task in the Codex clone, run `.venv/bin/python scripts/task_usage.py` and save its `at` value. After the work, run the same command with `--since <at>` to get reported tokens excluding cached input, model, effort, and the latest limit windows. Use `--until <at>` to reproduce a count later, or `--session <id>` to select its Codex thread. Finish any later review or fix work in its own measured interval. Log the count and measured UTC task times in `docs/learning/routing.md`. If a response has yet to reach the transcript, sample again after it completes. Record `n/a` if the tool cannot read both samples.

Dot's five-day review compares the number of Codex-led task rows with real counts and checks them against Codex's own session totals. Revert the helper and its prompt references to return to manual counts.

## Launcher brief checks

Generate and fill the locked-test table in briefs under `docs/plans/` before invoking the launcher. Claude Code and Codex
as pilot lead prepare the table. Vibe reviews the checked diff and Dot relays the result. A new task needs a name that
has no completed run in the launcher records. A resumed task keeps its recorded brief digest and original table check.

The launcher's `runs/task-launcher/<run-id>/state.json` records `brief_locked_hit_count` and
`brief_locked_section_present`. Count records with status `brief refused` in the five-day workflow review with the owner
and Dot. The target is zero. Each refusal has its own record. Correct the brief and retry with the approved profile.
If the requirement catches nothing after two reviews, remove it from the launcher and template. Restore the launcher
from Git to revert both changes.

## Claude task counts

At the start of a Claude-led task, run `uv run python scripts/claude_task_usage.py` and save its `at` (or note the UTC time of the user's go-ahead); at the end run it with `--since <at>` (and `--until <time>` to reproduce a count later, `--session <id>` for another session). It reads this project's session transcript in `~/.claude/projects/` and counts each assistant message once: `tokens` leaves out cache reads (comparable with Codex's count), `total` includes them (the USAGE `T` figure), `models` lists every model seen. Subagents that write their own transcript files are not counted (`"subagents": "n/a"`). Log the figures and the times in `docs/learning/routing.md`; if the tool prints "Claude task usage unavailable.", record `n/a`. Dot's five-day review checks that Claude-led task rows have counts. Revert by deleting the script and this section (back to `n/a`).

## Paid models and services

Every usage check asks the user for all of these, never just one (PLAN point 43). A new paid service is added here in the same change that adds it.

- Claude: session and weekly % (also in `runs/usage/latest.json` when the status line has run), paid credits left in € (screenshot).
- ChatGPT / Codex: 5-hour and weekly % (`uv run python scripts/usage.py codex`).
- Mistral (Vibe): monthly budget, screenshot of admin.mistral.ai → Billing → Subscription (Vibe € of €255, resets on the 1st; pay-as-you-go off). 7 Dec 2026: €1.62 of €255.
- Screenshots, 2026-12-09 about 21:00 UTC: Claude session 7%, weekly 1%, credits €0 (monthly spend limit €100.06 of €100); Mistral (Vibe) €2.16 of €255.
- End of session, 2026-12-09 23:20 UTC: Claude session 30%, weekly 5% (resets Thu 02:00 and Wed 16 Dec 20:00), credits €0, monthly spend cap reached (€100.06 of €100, no paid overflow); Mistral Vibe €2.38 of €255, API €0.02 of €25.50 (both reset in 22 days).
- End of session, 2026-12-10 00:30 UTC: Claude session 50%, weekly 8%, credits €0, monthly spend cap reached (€100.06 of €100, no paid overflow); Mistral Vibe €2.46 of €255, API €0.02 of €25.50.
- 2026-12-10 ~19:50 UTC (owner): Claude session 16%, weekly 17% (resets Fri 00:00 / Wed 16 Dec 20:00; Usage page: at this pace it runs out Tue afternoon), credits €0, spend cap reached; Codex 5h 59%, week 9% (`usage.py`); Mistral Vibe €2.59 of €255, API €0.02 of €25.50.
- End of session, 2026-12-10 ~22:15 UTC (owner): Claude session 80%, weekly 26% (resets Fri 00:00 / Wed 16 Dec 20:00), credits €0, spend cap reached; Codex 5h 65%, week 10% (`usage.py`); Mistral Vibe €2.86 of €255, API €0.02 of €25.50.
- End of session, 2026-12-12 ~23:30 UTC (owner): Claude session 10%, weekly 50% (day 4 of 7, resets Wed 16 Dec 20:00; the app warns it runs out Tue night at this pace), credits €0, usage-credits toggle on; label until Wed `tight: Claude` (builder on Sonnet medium, work to Codex where possible); Codex 5h 12%, week 13% (`usage.py`); Mistral Vibe €3.91 of €255, API €0.02 of €25.50 (reset in 19 days).
- End of session, 2026-12-13 ~18:45 UTC (owner): Claude session 45% (resets 20:20), weekly 67% (resets Wed 20:00), paid credits €0, usage credits off; Codex 5h 71% left, week 71% left; Mistral Vibe €5.00 of €255, API €0.02 of €25.50. My minutes for the day: about 450.
- End of session, 2026-12-13 ~22:40 UTC (owner): Claude weekly 72% (resets Wed 20:00), session 14% at the last reading, paid credits not restated (usage credits off); Codex 5h 23% used, week 41% (`usage.py`); Mistral Vibe about €5.05 of €255, API €0.02 at the last screenshot. My minutes since the morning session: about 120.
- End of session, 2026-12-15 ~21:00 UTC (owner): Claude session 23% (resets 22:40), weekly 77% (resets Wed 20:00; app says on track; pause line 92% until the reset, then 85%), paid credits €0, usage credits off; Codex 5h 22% used, week 3% used (new window; owner: 5h 78% left, week 97% left; ChatGPT now has one usage meter shared by chat and Codex); Mistral Vibe €5.52 of €255, API €0.02 of €25.50. My minutes this session: about 90.
- 2026-12-18 ~21:30 UTC (owner): Claude session 47% (resets 21:40 UTC, so fresh now), weekly 23% (resets Wed 23 Dec 20:00 UTC), paid credits off, monthly limit reached (€100.06 of €100); Codex 5h 76%, week 58% (`usage.py`; 5h resets about 22:02 UTC); Mistral Vibe 2%, API under 1% (page shows % only, no €; resets in 13 days; pay-as-you-go off); no other paid service. Owner's "what's next" questions last session: about 8; minutes unknown. Label: `tight: Claude`.
- Earlier screenshot, 2026-12-08 about 02:20 UTC: Claude paid credits €7.91 left; Mistral (Vibe) €1.96 of €255. Monthly spend cap at 01:25: €69.21 of €82 used (a hard limit).
My minutes on 7 Dec are approximate: about 270 for the day (the user's 4 to 5 hours), split 100 / 60 / 110 over the three runs.
