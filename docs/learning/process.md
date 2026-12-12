# Process

Changes to how we build, and whether they worked.
Written by Claude Code; `/end-session` adds at most 3 lines per session.
Cap: 150 lines.

## Promotions

Status: `active` (not measured yet), `better`, `no gain`, `worse`, `reverted`. `scripts/harvest_check.py` alarms on
`worse` until the row says `reverted`.

| Date | Name | Before → after | Expected effect | Measure (after 3–5 runs) | Status |
|------|------|----------------|-----------------|--------------------------|--------|
| 2026-12-05 | Test container for Codex feedback | Codex had no test feedback → throwaway container | Codex sees real failures, 2 fix rounds at most | Fix rounds per part | active |
| 2026-12-05 | Windows after Vibe | Windows any time → only after Vibe's diff review | Unreviewed code never runs on the host | Count of pre-Vibe host runs (target 0) | active |
| 2026-12-05 | Fix rounds on astra medium | high → medium | Less Codex usage, same pass rate | Codex % per fix round | active |
| 2026-12-05 | Commit after every step + limit stops | End-of-task commits → every step; STATUS names limit + reset | No lost work at a limit | Lost work / clean resumes | active |
| 2026-12-05 | Gate on Windows and Linux with skip parity | One system → both | No test runs nowhere | Tests skipped on both systems (target 0) | active |
| 2026-12-05 | Claude model per step | Opus for everything → Opus plans, Sonnet routine, Haiku probes | Less Claude usage | Claude % per run | active |
| 2026-12-06 | Mutation check before every lock (PLAN 33) | locks without a check → Codex sol mutation check, fix round for real gaps | Fewer test gaps reach `checks/locked/`; real gaps found per lock > 0 at first | Real gaps per lock and Codex tokens per lock in the mutation table below; after 3 locks with no real gap, slim or drop | new |
## Loop-rule exceptions

Rounds past a loop's limit (AGENTS rule 10), each with the user's yes. Dot's 5-day review checks whether they repeat.

| Date | Loop | Limit → used | Why | Outcome |
|------|------|--------------|-----|---------|
| 2026-12-05 | PR (c) c2 Codex fix rounds | 2 → 3 | Re-check of round 2 found 1 medium: the commit write-back copies had no byte cap (2-line fix) | Done: cap locked in `test_caps.py`; #19 merged |
| 2026-12-06 | PR #26 mode-comparison fix rounds | 2 → 3 | The user asked for the 2 low review findings to be fixed in the PR | Done, re-checked: no findings |

## Pilot exceptions

- 2026-12-08: The owner ran the patched host launcher from commit `0d183e6` on Windows before Vibe reviewed it. This was a safety-only exception to test the review tool itself with the capped probe. The probe hit its deadline with no recorded model usage. The candidate review and full gate remain pending.
- 2026-12-08: The owner approved a safety-only Windows run of the patched Codex session launcher before Vibe review. Scope is startup isolation and tool inventory verification. The host copy and live restart are pending.

## Mutation checks

One row per mutation check before a lock (PLAN point 33). Dot reads it; 3 locks in a row without a real gap → the builder proposes dropping or slimming the rule.

| Date | Run | Files | Score before | Score after | Real gaps | Codex tokens (check + fix) | Locks in a row without a real gap |
|------|-----|-------|--------------|-------------|-----------|----------------------------|-----------------------------------|
| 2026-12-06 | 2026-12-06T1050_budget-cleanup (PR #23) | test_gate_newlines, test_harvest_mode, test_nightly_timeout | 24/33 | 31/33 (all 7 real gaps closed, 19 cases added; 2 accepted: Mode parsed but unused, KILL_TIMEOUT_S) | 7 | 78,844 + 42,047 | 0 |
| 2026-12-06 | 2026-12-06T1817_nightly-medium-cap | test_nightly_review | 9/10 | 10/10 | 1 | 24,070 + 14,912 | 0 |
| 2026-12-06 | 2026-12-06T1817_nightly-medium-cap | test_harvest_modes_compare | 15/17 | 17/17 | 2 | 26,571 + 21,354 | 0 |
| 2026-12-07 | usage script (PR #29) | test_usage | 20/25 | 25/25 | 5 | 39,554 (check and fix in one run) | 0 |
| 2026-12-07 | 2026-12-07T2129_nightly-timeout-output | test_nightly_test_output | 7/8 | 8/8 | 1 | unavailable | 0 |
| 2026-12-07 | nightly per-part progress (PR C) | test_nightly_parts | 8/12 | 12/12 | 4 | 61,698 | 0 |
| 2026-12-07 | pilot part 1 (session_host) | test_session_host | 13/14 | 14/14 (missed one re-run: killed) | 1 | 57,321 | 0 |
| 2026-12-08 | pilot parts 2 and 3 (host checks, publisher) | test_session_checks, test_publish_pr | 12/20 | 20/20 | 8 | 44,549 + 79,291 | 0 |
| 2026-12-08 | proposed nightly timeout isolation | test_nightly_timeout | 1/1 | 1/1 | 0 | Within the 4,442-token task | n/a (lock pending) |
| 2026-12-08 | pilot launcher test replacements | test_session_checks, test_session_host | 14/14 (7 each) | 14/14 | 0 | Within 17,253 tokens including worker-review transport | n/a (locks pending) |
| 2026-12-10 | 2026-12-10T1820_mutation-locks (6 locks, 1 a `git mv -f` replacement) | test_task_usage, test_nightly_timeout, test_gate_timeouts, test_review_formats, test_review_prose, test_claude_task_usage | 33/50 | 50/50 (17 cases added; 17 re-checks killed) | 17 | 68,232 + 50,050 | 0 |
| 2026-12-10 | 2026-12-10T2028_pr-d (PR (d), Claude fixed the gaps per the owner) | test_repo_lock, test_agents_md, test_pg_run_store_offline, test_api_compose_static (+ host: main.py routes vs test_app_routes, which hangs in the Codex sandbox) | 24/40 Codex + 5/8 host | 38/40 + 6/8 (15 real gaps closed by Claude: 10 test cases added or sharpened; 14 Codex survivors re-checked and killed, 13 on the host, the symlink one on Linux; equivalent: `>`/`>=` at the ticket-expiry millisecond, the resolved-parent check in `queue.py`, docs/redoc pages while `openapi_url=None`) | 15 | 34,786 (stopped at baseline: TestClient hang) + 61,957; fix by Claude | 0 |
| 2026-12-10 | 2026-12-10T1905_host-tools (standard host tools) | test_host_standard, test_stop_gate_receipt | 37/43 | 40/43 + 3 killed by locked tests (`test_gate_newlines`, `test_stop_gate`) | 3 | 55,206 + 48,028 | 0 |
| 2026-12-12 | 2026-12-12T1845_shared-core-4a1 | test_roster | 7/7 | 7/7 | 0 | n/a (no separate mutation sample) | n/a (lock pending) |
| 2026-12-12 | 2026-12-12T1918_shared-core-4a2 | test_generation | 6/6 | 6/6 | 0 | n/a (no separate mutation sample) | n/a (lock pending) |
## Credit estimates

One row per session on paid credits. Next estimate = tokens × the last row's real rate.

| Date | Session | Claude tokens | Estimate | Real | Real € per M tokens |
|------|---------|---------------|----------|------|---------------------|
| 2026-12-06 | c9f90899 (PR #26) | 7.1M | €3.7 (at €0.52/M) | €5.86 | 0.83 |
| 2026-12-06 | c9f90899 (whole session, second reading) | about 9.6M | €7.9 (€2.7 left) | €8.91 (€1.67 left) | 0.93 |
| 2026-12-07 | f284b811 (up to the 20:37 screenshot) | 5.6M | €5.2 (at €0.93/M) | €3.14 (€15.83 → €12.69), planning chat included | at most 0.56 |
| 2026-12-07 | f284b811 (20:37 to 22:02) | about 9.8M | €5.5 (at €0.56/M) | €6.97 (€12.69 → €5.72), planning chat included | about 0.71 at most |
| 2026-12-07 | f284b811 (whole session) | 19.2M | €13.6 (at €0.71/M) | €15.93 (€18.75 → €2.82), planning chat included | 0.83 at most |
| 2026-12-07 | f284b811 end + 8c3a0636 start (after the €10 top-up) | about 4.7M | about €11 left (stale: this session repeated it without adding new tokens) | €2.73 (€12.82 → €10.09), planning chat included | about 0.58 at most; margin 25% → 10% (the floor) |
| 2026-12-07 | 8c3a0636 (22:45 screenshot to the end of part 1) | about 8.3M | €5.3 spent, €4.80 left (at €0.58/M, margin 10%) | €4.47 (€10.09 → €5.62), planning chat included | about 0.54 at most; margin stays 10% |
| 2026-12-08 | 8e216d12 (start reading to the end of the compaction) | about 1.2M (compaction call estimated) | about €0.7 spent, €3.8 left (at €0.54/M, margin 10%) | €3.75 (€4.54 → about €0.79, the user's figure before the €10 top-up), planning chat included | rate kept at 0.54; planning chat share about €3.1; margin 10% → 100% (the cap) |
| 2026-12-08 | 8e216d12 (top-up to after part 2) | about 2.5M | about €2.7 spent, €8 left (at €0.54/M, margin 100%) | €0.87 (€10.79 → €9.92), planning chat included | about 0.35 at most; margin now 42% (average of 17%, 10% and 100% for the last 3 sessions; floor 30%) |
| 2026-12-08 | 8e216d12 (after part 2 to the 02:01 screenshot) | about 2.9M | €1.4 spent, about €8.5 left (at €0.35/M, margin 42%) | €1.16 (€9.92 → €8.76), planning chat included | about 0.40 at most; margin stays 42% |
| 2026-12-08 | 8e216d12 (whole session, to the approval) | about 11M | €5.9 at €0.54/M | €6.63 (€4.54 → €0.79, top-up, €10.79 → €7.91), planning chat included | 0.60 at most; session margin value 12%; average of 17%, 10%, 12% is 13%, so the 30% floor applies |

The user's claude.ai planning chat uses the same credits: log its share separately as real spend minus the builder's estimate, and never correct the builder's rate by that whole gap. 7 Dec: the estimate was above the real total, so the share is unknown.

## HARNESS CHANGES log

One line per change: name: before → after; how it helps; how it's measured.

- 2026-12-12 Shared-core generation: hand-maintained pilot briefs → indexed sources and per-output SHA-256 digests. The builder and Dot review changed or stale outputs during closeout and the five-day review. Measure reproducibility, selective updates and pilot brief lengths. Revert the generation and prompt commit to restore the prior briefs.
- 2026-12-08 Pilot Codex task usage: manual figures or n/a → transcript token deltas and limit readings at task boundaries. Dot measures routing rows with actual counts against Codex session totals.
- 2026-12-05 Limit-stop STATUS: limit, reset, next step → plus session ID and "idle since <UTC>"; Dot can verify and resume the same session; Dot's resumes done/missed/failed in `dot.md`.
- 2026-12-05 Test container /tmp: `--tmpfs /tmp` (noexec) → `--tmpfs /tmp:exec`; locked tests that run a git hook from tmp_path can pass on Linux (still no network, read-only root, no capabilities); gate failures caused by the container (target 0).
- 2026-12-06 USAGE Claude cell: `S a→b, W a→b` only → also `T <total tokens>` on paid credits (token runs compared only with token runs); the usage-claude alarm keeps working after the weekly limit runs out; SKIPPED Claude cells in harvest_check output (target 0).
- 2026-12-06 USAGE weekly part: documented as required → optional (`S`/`5h` alone counts, a W-only cell is skipped); no false SKIPPED for unmeasured weekly starts; SKIPPED lines per /end-session.
- 2026-12-06 Learning harvest live (#21): Sonnet gate subagent → `scripts/gate`; plain prompts → `build_prompt.py` (expertise first, anonymous reviews); no Stop hook → `stop_gate.py`; no alarms → `harvest_check.py`; AGENTS rules 14–16; measured per the learning-hooks table in `docs/plans/learning-harvest.md`.
- 2026-12-06 Budget mode: no rule → on at weekly >85%, paid credits or the user's word (Sonnet medium orchestrates; Codex codes, Vibe reviews, gate script tests); fewer Claude tokens and euros per run; USAGE `mode` column, Dot compares modes.
- 2026-12-06 Split then route: one model per spec → hard/easy sub-tasks routed to astra/sol, escalate after 2 failed gates; cheaper easy parts at equal fix rounds; routing.md log, Dot compares split vs not split.
- 2026-12-06 Start-token cap: 40,000 on the total (always about 52k, alarm every session) → 20,000 on our part only; the alarm fires only on what we control; `harvest_check` start-token alarms per session (target: rare).
- 2026-12-06 Process-stop rule: ask before any kill → own processes may be stopped then reported, others need the user's OK; Codex launched in its own call; fewer interruptions without stray kills; findings.md rows of type process (target 0 unasked kills).
- 2026-12-06 Mutation check before every lock: locks after a green gate and a diff review only → Codex sol mutation check, fix round for real gaps; fewer weak locked tests (PR #23: 9 of 33 mutations survived a green gate); mutation table in process.md, real gaps per lock and Codex tokens per lock.
- 2026-12-06 Gate newline check and nightly timeout: no check, nightly `run(timeout=)` hangs → AST check (locked hits are `WARN newline:` lines in `runs/gate/warnings.txt`, listed by /end-session), tree kill + 2-hour cap in the nightly; CRLF test fixtures and an 8-hour hang can't recur; WARN count per session, nightly runs ending before 04:00.
- 2026-12-06 Merged-branch cleanup: ask each session → /end-session deletes merged local branches with `git branch -d` (standing OK); one question less per session; local branch count after /end-session (target: only unmerged ones).
- 2026-12-06 Nightly model severity: up to high → at most medium; fewer false urgent findings; measured by high findings per report that the user rejects; revert by reverting the PR.
- 2026-12-06 Mode comparison: modes compared by hand → table in routing.md from USAGE (2 new columns); Dot's review sees cost and quality per mode; 3 PRs per mode, then a proposal.
- 2026-12-06 Replay candidates: none → one seeds.md line per PR; a later model test bench has real tasks; lines vs merged PRs.
- 2026-12-06 Mode switching: on and off by itself at thresholds → Dot suggests, the user decides, between tasks; no surprise model changes; switches accepted unchanged, limit stops (routing.md).
- 2026-12-06 Credit estimate log: estimate told, never checked → estimate vs real per paid-credit session; the next estimate uses the last real rate; error per session.
- 2026-12-06 Mode threshold: fixed 85% → tuned weekly with the user's yes (60–95%); fewer weeks running out or left unused; paid euros and unused % per week (routing.md).
- 2026-12-06 Dot scope: broader remote hands → approval cards, alerts, read STATUS/handoff, resume only; smaller reach on the PC; check-in gaps and mistakes in dot.md.
- 2026-12-07 Usage file: screenshots only → `scripts/usage.py` into `runs/usage/latest.json` (Claude via the status line, Codex via app-server); Dot and the builder see limits without asking; values that differ from the user's screenshots (target 0), `unknown` readings; revert: remove the status line entry and the script.
- 2026-12-07 Nightly test timeout: result text only → report note with branch and last test plus capped output in `tests_timeout.log`; Dot checks on the five-day review how many timeouts have a test name and a stack dump; revert the timeout diagnostics change.
- 2026-12-07 Usage checks: Claude (and sometimes Codex) → every paid model and service, list in USAGE.md; no service forgotten; checks missing a service (target 0).
- 2026-12-07 STATUS "For me" box: none → 5 plain lines on top, written by /end-session; the user sees the state without jargon; Dot's review asks if it was enough.
- 2026-12-07 Rules for one model: applied only to that model → to all models unless the user says model-specific, else ask; no rule gaps between models; cases where the user had to repeat a rule for another model (target 0); revert: remove AGENTS rule 21.
- 2026-12-07 Capacity routing: one budget mode for Claude → statuses, fit check and role swaps for every model; fewer limit stops and unused limits; limit stops mid-task, paid euros per week, estimate error (routing.md); revert: `git revert` of the PR.
- 2026-12-07 Nightly progress: bookmark per branch only → per diff part; the whole diff gets reviewed over several nights; parts left per night in the report (target: falling to 0), repeated findings; revert: `git revert` of the PR.
- 2026-12-07 Nightly 6 Dec verdicts: of 3 high and 11 medium findings 1 agreed (tests not run), 13 disagreed (written on the report's Orchestrator lines; the user's rejections go on the User lines).
- 2026-12-07 Obsidian vault: none → read-only copy with hourly sync and a usage page; the user can read state and limits without the builder; bookmarks seen in the recently-opened list (`_me/opened.json`), the user's answer on 21 Dec; revert: delete the scheduled task and `C:\Vault`.
- 2026-12-07 Vault question in approvals: none → every new feature, log or file says vault yes/no and why; the vault stays complete without extra questions; items the user had to ask for (target 0).
- 2026-12-07 Next-session orchestrator pilot agreed (PLAN point 47): Claude only → Codex pilot; sessions can run without Claude credits; sessions per orchestrator, gate passes, fix rounds, cost; revert: Claude orchestrates.
- 2026-12-07 Paid balance estimate: only the user's screenshots (the €3 line was crossed unseen, €2.82) → running estimate and a warning at €5; times the line is crossed without a warning (target 0), estimate error at each screenshot; revert: screenshots only.
- 2026-12-07 Orchestrator pilot approved: Claude leads and publishes → in pilot sessions Codex leads, host scripts check, the user publishes (rule 11 exception); sessions without Claude credits; sessions per orchestrator, gate passes, fix rounds, cost, the user's manual steps per PR; revert: drop the exception, Claude orchestrates.
- 2026-12-07 `scripts/session_host.py` (pilot part 1): chat started by hand → one command with facts, untrusted folder and refusals; Codex can lead a session; sessions per orchestrator and the user's manual steps; revert: delete the script and prompts, Claude orchestrates.
- 2026-12-08 Pilot host checks: manual checkout and review → owner-run gate and review tied to a fetched commit; Dot compares gate results, findings, elapsed time and owner steps every five days using runs/host and session summaries; revert part 2 to resume manual checks.
- 2026-12-08 Pilot publication: manual push → owner-run exact-commit publisher after clean review and full gate; reduces release mistakes; Dot checks refusals and PR retries at the five-day review; revert the publisher change to restore manual publication.
- 2026-12-08 Pilot console output: encoding errors → replacement only on console streams; keeps reviews and previews usable; measured by two cp1253 regression tests.
- 2026-12-08 Pilot review artifact: raw byte cut → UTF-8 boundary cut; keeps stored output readable; measured by a regression test with a split character.
- 2026-12-08 Paid balance margin: jumps to each reading's value → average of the last 3 sessions, never under 30% while the user's planning chat is active; steadier estimates; estimate error at each screenshot; revert: per-reading self-tuning.
- 2026-12-08 Model tracking: a routing note per session → a row per task (model, effort, gate passes, fix rounds, tokens, time) and per review (reviewer model, real vs false findings, cost); the cheapest passing model and effort per task type; fix rounds and tokens per type; revert: drop PLAN point 49 and the two tables.
- 2026-12-09 Session plan (AGENTS rule 25, PLAN point 50): none → a short plan before any task (per task agent + model + effort; per agent its role), updated at each swap; planned vs actual in the run summary; helps the 5-task cheapest-option review see where models drifted; measured by mismatch rows in routing.md; revert: drop PLAN point 50, AGENTS rule 25, the session-plan lines in both start-session prompts and the end-session command, and the seeds row.
- 2026-12-09 Reading to check, no action: Codex weekly showed 86% at the 8 Dec stop and 99% on 9 Dec (`usage.py codex`); odd, check against the next reading.
- 2026-12-09 Gate deadlines: none → 15 min per gate half (tree killed, labelled Linux container removed), 30 min outer for the host gate, tails of a failed gate in `gate_tail.txt` and stderr, `sh` found in Git for Windows, parser accepts findings with or without `SEVERITY:`, raw review printed on any failed worker review; a healthy half takes 3 to 4 minutes so a good run is never cut; measured by `timed out` problems in gate output and by reviews that no longer read as unreadable; revert: restore `subprocess.run` in `scripts/gate.py` and drop `scripts/tree_run.py`.
- 2026-12-09 Session plan wording: model → full model name (`Codex · GPT-6.2 Astra`, `Claude · Opus`, `Vibe · Mistral Large 4`) so the planned-vs-actual comparison is exact; same revert as the session-plan rule.
- 2026-12-09 `scripts/worker_review.py` in the repo: only in the clone's untracked `runs/host/` → versioned in `scripts/`, format example in the prompt, raw review printed on a failed review; reviews can no longer hide findings; measured by reviews that read as unreadable; revert: use the clone copy.
- 2026-12-10 Label and spend cap: a reached monthly spend cap read as red → only plan windows decide the colour, the cap only blocks paid overflow (PLAN 45, AGENTS 17, start-session, Codex start prompt); stops a wrong `low: Claude` label banning Claude-heavy work; measured by the owner's label corrections at session start.
- 2026-12-10 End-of-session docs PRs: always a Vibe review (rule 11) → raw gate only when every path is a status or log file (PLAN 52); saves a review per closeout; measured by exempt PRs logged here and bugs later traced to them; revert by dropping PLAN 52.
- 2026-12-10 Every surface: rules written for one surface → each rule or workflow change states Claude Code, Codex, Vibe and Dot (PLAN 53, AGENTS 26); first pass on the session plan found 3 surface gaps (findings); measured by surface gaps per rule; revert by dropping PLAN 53.
- 2026-12-10 Trailing review prose: any prose after Vibe's answer → NOT CLEAN; now dropped only when it names no severity and no file:line, and the prompt asks for answer lines only; measured by reviews refused for prose; revert the `strip_trailing_prose` call in `scripts/worker_review.py`.
- 2026-12-10 Claude task tokens: `n/a` → `scripts/claude_task_usage.py` counts per task from the transcript; measured by Claude rows with counts in `routing.md`; revert by deleting the script.
- 2026-12-10 Exempt closeout (PLAN 52, first use): `chore/end-session-2026-12-10` touches only `docs/STATUS.md`, `docs/LESSONS.md`, `docs/USAGE.md`, `docs/learning/` (alarms, approvals, findings, process, routing, seeds, skill-candidates); raw gate only, no Vibe review.
- 2026-12-10 Standard host tools (PLAN 54): raw `gate.sh` (FAIL from the main checkout, Linux run by hand in the clone, no receipt) → `worker_review.py` + `session_host.py gate --full` with a receipt per head commit, `--accept-finding` by exact location, `--docs-only` for closeouts, Stop hook reads the receipt; one command per gate, no false FAIL, accepted findings named; measured by receipts per merged PR (target: all) and accepted findings per PR.
- 2026-12-10 `/review-gate` skill: fetch, review and gate by hand each PR → one project command (`.claude/commands/review-gate.md`); same steps every time, fix rounds by the plan's coder; measured in `docs/learning/skills.md` (uses, rounds, failures by step, scratch .sh use); revert by deleting the command and its rows.
- 2026-12-10 Review before host run: Codex code could run on the Windows host before its review → only after its review (before it, only in the Codex container or the gate's `--linux-only` container; AGENTS rule 11, PLAN 54); untrusted code never runs on the host unreviewed; measured by findings.md process rows (target 0).
- 2026-12-10 Exempt closeout (PLAN 52): `chore/end-session-2026-12-10c` touches only `docs/STATUS.md`, `docs/LESSONS.md`, `docs/USAGE.md`, `docs/learning/` (approvals, findings, process, seeds, skills, skill-candidates, expertise/codex); raw gate only, no review.
- 2026-12-10 HARNESS CHANGES (PR (d) closeout): expertise/codex.md sandbox line: "socket-opening async tests hang" → also names Starlette TestClient, deselect by name, host re-checks; avoids a stalled mutation baseline like run 1; measured by Codex runs that stall at the baseline (0 expected).
- 2026-12-11 Mutation check for the GitHub base migration: 20/21 killed initially. The publisher test advanced GitHub and its local tracking ref together. Resetting that fixture ref to the prior commit exposed a missing refresh. Rerun: 21/21 killed across twelve proposed replacements. Codex tokens n/a. Locks await owner approval.
- 2026-12-11 Git base: local master → verified refs/remotes/github/master in main, gate and clone (option B). Measure three yes lines at each start and zero stale-base reviews.
- 2026-12-11 Publication: optional attribution and auto-filled PRs → unattributed commits, descriptions and comments and explicit PR body files. Measure zero attribution lines and empty PR descriptions at closeout.
- 2026-12-12 HARNESS CHANGES: step 4 phase report: file list from the coder's memory → from `git diff --stat`, with the builder's `git diff --stat` as the source of truth; stops wrong change summaries; measured by report vs diff mismatches per phase (0 expected).

- 2026-12-12 Shared-core delivery and migration: separate prompt prose and manual copies → generated role bodies and an owner migration bound to the reviewed SHA and operation digest; measure guide and format duplication, selective installs and exact-byte restoration in the Windows rehearsal; builder reviews the copy evidence and Dot reviews drift at the five-day check; revert the phase and restore the prior installed copies by receipt.
- 2026-12-12 Phase 4a.3 mutation check: 5/5 killed for the pilot bound, roster aliases, review format assembly, expected head and staged copy verification. All five killed on the first mutation run. Codex tokens n/a.
- 2026-12-12 HARNESS CHANGES: coder phase template: silent on host runs → "Ruff and any Windows-only test: never on the host; report them as not run"; keeps unreviewed Codex work off the host (rule 11); measured by rule-11 deviations per phase (0 expected).
- 2026-12-12 HARNESS CHANGES: coder phase report: a skipped test could be reported as passed → skipped tests are reported as skipped, with where each test ran; stops false coverage claims; measured by report vs gate skip list mismatches per phase (0 expected).
- Shared-core gate: legacy gate → core-aware trusted gate with per-invocation evidence. Blocks stale, orphaned or owner-pending deliveries. Measure checks with drift and stale files missed by a passing gate.
- Obsolete delivery scan: Markdown in nested output directories → files of any extension in every output directory, including the root. Measure obsolete deliveries caught.
- Reviewer numbering: duplicate 13 → consecutive 13–15 in the guide and regenerated reviewer prompt. Verify the generated bytes against the core.
- 2026-12-12 Shared-core 4a.4 mutations: 6/6 killed after the baseline passed (root, extension, installed copy, body tamper, replay, deduplication). Codex tokens n/a. Evidence: runs/2026-12-12T2116_shared-core-4a4/summary.md.
