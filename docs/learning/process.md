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
| 2026-12-13 | 2026-12-13T1108_codex-container-mutations (aeb3c47) | test_container_static, test_harvest_stdout | 19/24 | 24/24 | 5 (lock mount target, pip lock path, two platform markers, stdout encoding). One equivalent pip option reorder survived both runs. Windows script and live checks pending. | n/a | 0 |
| 2026-12-13 | container checks, `scripts/codex_image.ps1` (owner script) | test_image_script | none: no PowerShell in the Codex container | no mutation coverage; only the builder's one check that the owner-command test fails on the pre-fix script (2 of 2 failed) | 0 | n/a | n/a |
| 2026-12-13 | Shared core 4b.1 mutation-id=M-shared-core-4b1 | test_lesson_evidence.py (test_each_landing, test_unapplied, test_model_scope) | 19/19 | 21/21 | 0 | n/a | n/a (lock pending) |
| 2026-12-17 | guard-three-fixes | test_guard_chains.py, test_guard_commands.py, test_guard_worktrees.py | 397/490 | 453/500 (90.6% raw, 95.6% excluding 26 equivalents) | 21 survivors counted as non-equivalent (12 platform or spelling cases, 9 other coverage gaps) | unknown | n/a (lock pending) |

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


- Shared-core gate: legacy gate → core-aware trusted gate with per-invocation evidence. Blocks stale, orphaned or owner-pending deliveries. Measure checks with drift and stale files missed by a passing gate.
- Obsolete delivery scan: Markdown in nested output directories → files of any extension in every output directory, including the root. Measure obsolete deliveries caught.
- Reviewer numbering: duplicate 13 → consecutive 13–15 in the guide and regenerated reviewer prompt. Verify the generated bytes against the core.
- 2026-12-12 HARNESS CHANGES: installed `.claude/commands` (start-session, end-session, review-gate): hand-kept → generated from `shared_core/`, installed by the owner; the gate checks them; measured by drift.
- 2026-12-12 HARNESS CHANGES: six shared-core tests: proposed → `checks/locked/shared_core/`; the normal run, gate and nightly now check the core; measured by failures they catch.
- 2026-12-12 Shared-core counts, 4a.5 session: 3 gate and generator checks recorded in 4 event files, 2 with drift, 3 distinct stale files, 0 missed stale files, 3 owner-pending copies (installed this session).
- 2026-12-12 HARNESS CHANGES: AGENTS rule 2 and PLAN lock flow: unstated → one approval per `git mv` (`-f` only to replace), run from the locked location first, exact gate command; measured by failed post-lock gates.
- 2026-12-12 HARNESS CHANGES: coder role, builder role, reviewer item 4 and 16, Codex guide: lesson lines added (file counts, skipped tests, design checks, skip findings, locked location); measured by repeats.
- 2026-12-12 Shared-core counts, end of session: 5 recorded checks and writes by 23:10, 2 with drift, 3 distinct stale files, 0 missed stale files, 3 owner-pending copies (installed).

### Shared-core 4a mutation evidence for the lock decision

| Phase | Killed | Survived | Coverage and evidence |
|-------|--------|----------|-----------------------|
| 4a.1 | 7/7 | 0 | Roster completeness, adapter paths, required capabilities, verified models, alias collisions, same-model reviewer and coder-family reviewer. `runs/2026-12-12T1845_shared-core-4a1/summary.md` |
| 4a.2 | 6/6 | 0 | Command input, selected roster records, case aliases, strict pilot limit, stale body and unmanaged-file refusal. `runs/2026-12-12T1918_shared-core-4a2/summary.md` |
| 4a.3 | 5/5 | 0 | Strict pilot limit, redaction aliases, review format assembly, expected head and staged copy verification. `runs/2026-12-12T2025_shared-core-4a3/summary.md` |
| 4a.4 | 6/6 | 0 | Obsolete files in the root and with non-Markdown extensions, installed-copy check, body tamper, evidence replay and event deduplication. `runs/2026-12-12T2116_shared-core-4a4/summary.md` |
| 4a.5 | 3/3 | 0 | Both boundary cases pass on the baseline. Changing `> 8192` to `>= 8192` fails the acceptance case. Changing it to `> 8193` or reducing the read from 8,193 to 8,192 bytes fails the refusal case. Each mutation ran separately in memory in the Codex container. `runs/2026-12-12T2217_shared-core-4a5/summary.md` |

The five phase runs report 27/27 kills, including the pilot-limit mutation in both 4a.2 and 4a.3. Phase 4a.5 scored 3/3 on the first round and 3/3 at close, with 0 fix rounds and no reported Codex token count. The earlier results are carried forward from their phase summaries. The builder's lock decision and final gate remain pending.

- 2026-12-13 Applied lessons and closeout moved from prose reminders to tagged evidence or dated review with a required passing check. Track verified and pending IDs.
- 2026-12-13 Claude Code start moved from a capacity-label model rule to Sonnet 5.5 medium by default and Opus 5.5 medium for design-heavy work. The builder guide records the workflow. Measure planned versus actual model and effort in routing.
- 2026-12-13 mutation check, guide rename: 8 killed, 5 survived, then 6/6 after the pointer test; fence rule tests 8/8; guard commands test 24/28, then 41/42 with the survivor equivalent (PR #56).
- 2026-12-13 Harness: rule 13 owner-only Claude project files, deny rules, merge directory-rename detection off, reset-aware Codex start rule, autonomy rule 28. Measure as each PLAN point says.
- 2026-12-13 Shared-core counts, the whole day: 24 checks and 8 writes recorded, 2 checks with drift (AGENTS.md mid-edit), 2 failed writes, 0 missed stale files, 0 owner-pending copies.
- 2026-12-13 HARNESS CHANGES: rule 29 (new): third fix round automatic → owner chooses after two; measured by `docs/learning/fix-rounds.md`. Rule 28 (new): ask or do alone listed; measured by problems and owner minutes in `autonomy.md`. Rule 20: rehearsal also runs the lesson check; measured by evidence failures after a lock.
- 2026-12-13 HARNESS CHANGES: rule 13 and deny rules: agents could edit Claude commands → only the owner; measured by fence breaches. Gate: verifies new lessons; measured by lesson failures. Harvest: PR trends and retirement; measured by alarms. Merge rename detection: on → off; measured by wrong moves. Codex start: 30% floor → reset-aware; measured by limit stops.
- 2026-12-13 Exempt PR (PLAN 52, no Vibe review): the 13 Dec closeout on `chore/closeout-2026-12-13`; paths `DECISIONS.md`, `docs/STATUS.md`, `docs/USAGE.md`, `docs/LESSONS.md` and `docs/learning/`; no rule text changed.
- 2026-12-13 HARNESS CHANGES: task launcher: hand-run `codex exec` -> `scripts/launch_task.py` (#62, not yet in use); measured by the seeds row. Codex CLI 0.174.0 -> 0.177.4 (#61); measured by fence checks. Rehearsals: happy path -> also the failure path across a commit (builder and reviewer guides, L-20261213-10); measured by stuck-state bugs found after merge.
- 2026-12-13 Shared-core counts, step 5 sessions: gates on #61 and #62 CORE PASS, 10 deliveries checked, 0 stale, 0 owner-pending copies (17 event files).
- 2026-12-13 HARNESS CHANGES: shared coder role: no acceptance rule -> a spec has one acceptance case per row of its decision table (L of 4 Dec, retired as applied); measured by missed-acceptance findings. Two 4 Dec lessons retired (approval A-lessons-20261213).
- 2026-12-15 HARNESS CHANGES: approved lock-gate helper: hand-run scratch .sh from the review-gate command -> `scripts/approved_gate.py` prepare, approve, bind, execute (#64; the guard hook still blocks its `--move` argument, so the scratch .sh was used for the gate once more); measured by scratch .sh use in `skills.md`. Owner install of a generated command: Copy-Item -> `migrate_shared_core.ps1 Install` (dry run, then `-Apply` with the digest); measured by install steps the owner reports. Pause line: Claude 85% -> 92% until the Wed 16 Dec reset (owner, reset-aware); measured by unused week budget at reset.
- 2026-12-15 Mutation check (mutation-id=approved_gate killed=159 total=160 accepted=1): first run 106 killed, after fix round 2 the other 53 of the 54 survivors killed, 1 equivalent (M079); Codex tokens n/a. Shared-core counts: gate on #64 CORE PASS, 10 deliveries checked, 0 stale, 0 owner-pending copies.
- 2026-12-15 Exempt PR (PLAN 52, no Vibe review): the 15 Dec closeout on `chore/records-step5-pr3`; paths `DECISIONS.md`, `docs/STATUS.md`, `docs/USAGE.md`, `docs/LESSONS.md` and `docs/learning/`; no rule text changed.
- 2026-12-16 HARNESS CHANGES: Obsidian dashboard (#66): vault reports written by hand -> `scripts/vault_sync.py` and `scripts/session_tasks.py` write `_live/`, `Sessions/` and `Roadmap.md` every 5 minutes (zero tokens); measured by `runs/vault/updates.jsonl` age and the owner's "what's next" asks; revert: turn the scheduled task off. /start-session and /end-session regenerated with the task list (owner install, 57692b2). Mutation checks (mutation-id=dashboard killed=377 total=379 accepted=2; mutation-id=guard_hook killed=252 total=260 accepted=8, replay of the builder set, fresh independent check not done); Codex tokens n/a. Shared-core counts: gate on #66 CORE PASS, 10 deliveries checked, 0 stale, 0 owner-pending copies.
- 2026-12-16 Cost notes: Vibe real catches on the hook 2 high, 1 medium, 2 low (all real) and 3 low on the dashboard; hook independent mutation check about 20 min of Codex for 55 real gaps; one approved scratch-script use for `approved_gate.py prepare` (the old hook blocks its `--move`); two brief-wording stops (about 5 min lost); Codex "turn failed" twice. No paid credits used.
- 2026-12-16 Exempt PR (PLAN 52, no Vibe review): the 16 Dec closeout on `chore/records-2026-12-16`; paths `DECISIONS.md`, `docs/STATUS.md`, `docs/USAGE.md`, `docs/LESSONS.md` and `docs/learning/`; no rule text changed.
- 2026-12-16 Mutation checks, launcher (#68), changed lines only: Codex 259/270; builder's own set 256/270 (476 generated, 270 sampled, controls ok), 14 survivors in message wording, boundaries and failure-class branches. Efficiency rules applied: one full gate target (2 runs: the lock head needed its own review), 2 Vibe reviews instead of 1 for the same reason.
- 2026-12-17 Mutation checks, changed lines: gate docs-list (#70) builder 250/270 (92.6%), Codex 269/300; hook round 4 (eb16a00) Codex 573/633 claimed, Astra 416/506 (82.2%), builder 210/270 (77.8%, 859 generated, controls ok). The coder's own 90% did not hold on an independent set.
- 2026-12-17 Mutation check, hook three fixes (2c80543): builder 234/270 = 86.7% raw (429 generated, controls ok, proposed tests only; locked hook tests cannot be pointed at a mutant). Below 90%: stopped, no fix round.
- 2026-12-17 HARNESS CHANGE: security PRs checked by code review and mutation only -> also a required Astra independent check (AGENTS rule 11, PLAN 58); helps: it found what both missed, twice; measured by its findings the others missed.
- 2026-12-17 Mutation check, hook two fixes (bdc09ec): builder and Codex both 104/114 = 91.2% on the same script, all mutants run. The independent check still found 1 unintended allowance.
- 2026-12-17 Shared-core counts, 16 to 17 Dec: 27 checks and 14 writes, 3 checks with drift (mid-edit or pending install), 2 failed writes, 0 missed stale files, 0 owner-pending copies at the end.
- 2026-12-18 HARNESS CHANGES: day and night lanes (day: quick checks, one gate, mutation only for risky code; night: full mutation, Astra, reruns, morning report, risky PRs as Draft until their night checks pass) approved as a design, built in 4 PRs, current rules stay until each part lands; helps: less waiting; measured by the owner's waiting share per PR (target under 25%); PLAN 59, 4 DECISIONS rows.
- 2026-12-18 Mutation check, session state (638faea): Codex Sol 65/128 before its test round, 127/128 after, 1 equivalent survivor; the independent check still found 8 issues (3 high), third time it beat code review and mutation.
- 2026-12-18 Shared-core counts, 17 to 18 Dec: 20 checks and 14 writes, 2 checks with drift, 2 failed writes, 4 stale files seen, 0 owner-pending copies.
- 2026-12-18 HARNESS CHANGES: codex service: no init, no pid limit -> `init: true`, `pids: 2048` (#74); stops a zombie leak that blocked all forks; measured by zombie count after each mutation run (target 0), 5-day workflow review; revert: remove the two lines.
- 2026-12-18 HARNESS CHANGES: rule 29: 2-round limit -> plus a variants sentence (a re-check that finds variants of the same problem means a simpler design next, not another patch round; #75); measured by fix rounds per PR; revert if they do not drop after two reviews.
- 2026-12-18 HARNESS CHANGES: builder briefs: free-form -> `docs/plans/brief_template.md` (smallest version, what is left out, approved behaviour that must not change; L-20261218-01 and -02); measured by Astra findings and earlier tests broken per PR; revert if no drop after two reviews.
- 2026-12-18 Mutation checks by the coder: harvest archive 12/12 (100%), quick check 89/89 then 24/24 (100%); no builder-side mutation run (docs-only and small host scripts); Codex tokens n/a.
- 2026-12-18 Shared-core counts (gate core-events, 4 heads this session): checks with drift 0, missed stale files 0 (target 0), owner-pending copies 0.
- 2026-12-18 HARNESS CHANGES: rule 29: owner asks after round 2 -> fix-round ladder (round 2 = same model one effort higher, alone; then one recommendation; brief-or-work cause stated each round; the doer never checks its own work; rule 28 no longer asks for round 2; PLAN 61); fewer stops for the owner; measured by fix rounds per PR and rounds that reach step (c); revert if rounds per PR do not drop after two 5-day reviews.
- 2026-12-19 HARNESS CHANGES: owner commands: `/review-gate` told the builder to run `approved_gate.py prepare` -> AGENTS rule 30, only the owner runs prepare and approve, the builder runs the named mkdir, git mv, commit, bind and execute after the owner's yes, nobody hides an owner command (PLAN 62; command text in `shared_core/commands/review-gate.md`); closes a gap the hook cannot see (script files); measured by agent runs of owner commands (target 0) in the 5-day review; revert by removing rule 30.
- 2026-12-19 Mutation checks by the coder: nightly fix 31/31 non-equivalent, crash traceback round 7 new cases fail on the old handler, unknown cells 28/28 (1 equivalent); no builder-side mutation run; Codex tokens n/a.
- 2026-12-19 HARNESS CHANGES: rule 29(b) effort line: round 2 had no answer when a session cannot raise its own effort -> a fresh session or subagent of the same model at the higher effort, briefed with the failure and the round-1 diff, effort actually used logged (PLAN 61 mirrors it); guide: owner install command line (own section, so no lesson digest changes); measured by rounds logged with the effort used; revert by removing the sentence and the line.
