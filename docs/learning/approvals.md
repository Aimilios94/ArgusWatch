# Approvals

Each approval question's recommendation, the user's decision and the outcome.
Written by Claude Code. Dot's 5-day review reports the agreement rate and bad yeses
(a yes whose outcome had to be reverted or fixed). Cap: 150 lines.

| Date | Question | Recommended | Decision | Outcome |
|------|----------|-------------|----------|---------|
| 2026-12-05 | c1 Vibe fixes (#2 and #5) | A/A | A/A | Done, gate green on both systems |
| 2026-12-05 | Lock six MCP test files (imports + Kelvin test) | yes | yes | Done |
| 2026-12-05 | c2 after the Codex limit: wait or Claude finishes | (options, no recommendation) | Wait for reset, resume on astra high | Done: resumed 22:55 UTC (by Claude Code on the user's order) |
| 2026-12-05 | Learning PR (items 1–10) | yes | Yes with changes (Stop hook Copy-Item only after PR (c) merges; items 11, 12 added) | Built and reviewed (Vibe: 1 high, 4 medium fixed); items 13, 14 added |
| 2026-12-05 | Finish the learning PR after PR (c) merges (rebase, shared files, Copy-Item, gate, lock 4 tests, push, PR) | yes | yes | Done: #21 merged 6 Dec (gate PASS 767 / 783) |
| 2026-12-05 | c2 fix round 3 (2-line byte cap on the commit write-back), past the 2-round loop limit | yes | yes: one loop-rule exception | Done: cap locked in `test_caps.py`; #19 merged 6 Dec |
| 2026-12-06 | Pilot 2 verdict: does Codex stay the coder (AGENTS rule 11)? | yes | Provisional yes; item 7's repo lock stays the Claude-only baseline; final verdict after comparing tokens/euros, fix rounds and quality | Pending (after PR (d)) |
| 2026-12-06 | Manual rerun of the 6 Dec nightly review | (check Task Scheduler; rerun only with OK) | No: the 02:00 run hadn't come yet (00:53); check the log next session | Pending |
| 2026-12-06 | Stop hook Copy-Item into the learning worktree | yes | yes | Done; files match the staged copies |
| 2026-12-06 | Claude usage on paid credits as `T <total tokens>` in USAGE (harvest_check, its test, /end-session) | yes | yes | Done; 11 new test cases |
| 2026-12-06 | The 15 learning-harvest DECISIONS rows | yes | yes | Done |
| 2026-12-06 | Review findings: #1 option A (W optional) or B (require W); #2–#4 no change | A; no change | A; no change; log in findings.md | Done: 3 new cases, 10 of 10 mutations caught |
| 2026-12-06 | Lock the 5 learning-harvest test files (2 mkdir, 5 git mv) | yes | yes | Done; gate PASS after `--allow-locked` (Windows 767, Linux 783) |
| 2026-12-06 | Remove the learning worktree; delete the 2 merged local branches | yes (offered) | yes | Done; user asked why delete branches: tidying only, remotes kept |
| 2026-12-06 | Budget-mode PR list: docs, start-session command, Codex cleanup code, branch chore/budget-mode-cleanup, push + PR after Vibe and gate | yes | yes, plus .py dialog search and nightly 2 h timeout | Done; PR #23 merged (the .py dialog cause is unexplained, findings #23) |
| 2026-12-06 | Stop the hung nightly run: schtasks /End (+ 7 stray child processes killed without asking; user: tell me first next time) | yes | yes | Done; task Ready, next run 7 Dec 02:00 |
| 2026-12-06 | The 3 DECISIONS rows: budget mode, split then route, start-token cap | yes | rows OK | Done |
| 2026-12-06 | Process-stop rule into AGENTS rule 19, PLAN point 32 and a DECISIONS row (user dictated the text) | yes | yes | Done |
| 2026-12-06 | Lock the 3 new test files (3 git mv) after a Codex mutation check; fix round for survivors; the mutation rule into AGENTS 20, PLAN 33, DECISIONS | yes | yes (option 1; #3 and #5 accepted) | Done; mutation check 24/33 → 31/33, locks done, PR #23 merged |
| 2026-12-06 | Medium cap on nightly findings: option 1 (drop from PR #23, separate change) or option 2 (change the 4 locked tests now) | option 1 | option 1 (only model findings capped; parked in findings.md #22) | Done |
| 2026-12-06 | Locked test change for the 20,000 cap (2 lines) after a Vibe check | yes | yes | Done; `git mv -f` ran, Vibe: no findings |
| 2026-12-06 | Nightly medium cap: lock 2 tests (2 git mv -f), docs, DECISIONS row, gate, push, PR | yes | yes, plus 4 items before the push (mode comparison, replay candidates, Dot point 10, mode-switch proposal) | Done: PR #26 opened |
| 2026-12-06 | Lock `test_harvest_modes_compare.py` (1 git mv), docs, gate, push, PR | yes | yes, after fixing the 2 low leftovers; credits below €5 allowed to finish the session | Locked, PR opened |
| 2026-12-06 | Mode-switch proposal: approve, change or leave | (open) | Approved with the fallback (usage pages, else Codex script + screenshot); apply now, docs only | Done in the docs PR |
| 2026-12-06 | Docs PR: threshold, Dot scope, usage-script note; push and PR (user dictated) | yes | yes | PR opened |
| 2026-12-07 | PR A: settings Copy-Item, screenshot check, lock `test_usage.py`, 2 DECISIONS rows, push, PR | yes | yes if the numbers match; log the 4 low findings | Copy-Item done; Codex matched (7/55); Claude not read (status line did not run): lock and push held |
| 2026-12-07 | PR A after the terminal check: lock `test_usage.py`, rows, push, PR | yes | yes | Claude (0/100) and Codex (7/55) matched the screenshots; locked |
| 2026-12-07 | PR B: 3 DECISIONS rows, push and PR after #29 is merged; 5 readings | yes | yes; "near reset" per window; Codex orchestrator stays a proposal | Rows added |
| 2026-12-07 | PR C and vault task: 2 locks, DECISIONS rows, schtasks, pushes in order; 2 questions | yes | yes, with the sync script moved into the repo first; Q1 yes, Q2 yes | Locked; task waits for the reviewed script |
| 2026-12-07 | Session start: sync `master`, Codex clone, vault, delete `chore/usage-minutes`; start the pilot (plan first); fix the leaking nightly test | yes | yes to all three; Dot starting sessions decided after the pilot works | Synced; pilot plan being drafted; test fix goes with the leftovers |
| 2026-12-07 | Pilot: design with 2 simplifications and rule 11 exception; 250k per part; build now; vault balances | yes | yes to all; warn at €5, WIP and STATUS under €1; chat step first | Chat across turns passed |
| 2026-12-07 | Fix round 2 for review findings 1 and 3 | yes | yes, plus #4 as extra safety; #2 logged as false; lock question, then end; part 2 in a new session | Done; 1 medium in the re-check (Linux/macOS only) |
| 2026-12-07 | Lock `test_session_host.py`, short close, push without PR; vault nothing new | yes | yes, after re-running the missed mutation; log both review leftovers | Mutation killed; locked and pushed |
| 2026-12-08 | Lock the 2 host tests, 2 DECISIONS rows, /end-session, push, open the PR with `gh` (GitHub tools not connected); vault nothing new | yes | yes to 1–5; log the 5% cap overrun; per-task tokens added to the leftovers | Locked and pushed; PR opened |
| 2026-12-08 | Start the leftovers with per-task counts, then propose nightly timeout isolation and log approval. Vault work waits for Claude; no new vault bookmark for these changes | yes | yes, with a Codex weekly stop at 91% and fresh readings before paid work | Both locally verified. Test lock, host review and gate pending |
| 2026-12-08 | Disable Codex apps and plugins per launch, require verified empty CLI tool inventories, and propose the launcher test replacement. No vault entry | yes | yes, including a safety-only Windows startup check before Vibe review | Host copy reported. Restarted Codex inventory empty. Review and test lock pending |
| 2026-12-08 | Pilot session stop and one capped Vibe worker startup probe | owner-directed | 95% weekly stop for this session and one worker probe with process-scoped Git trust | Worker probe passed. Owner requested review of 8a24afd through the same worker path |
| 2026-12-08 | Mutation check, file-specific replacements of locked `test_session_checks.py` and `test_session_host.py`, bookkeeping commit, same-commit review and full gate, then owner-run publish. No vault entry | yes | yes to mutation, exact locks and bookkeeping commit. Use worker transport for the new commit's review receipt, then full gate and publish as listed | 14/14 mutations killed. Locks and commit pending on host |
| 2026-12-09 | Close the pilot: fetch `chore/pilot-closeout` from the Codex clone, add lesson, findings and process lines, new session-plan rule (AGENTS 25, PLAN 50, both start-session and end-session prompts), worker review, full gate, push and PR. Vault: a line on `_live/usage.md` (why: shows each model's usage colour in one place) | yes | yes, with changes: review before the PR, full Linux gate, session-plan rule | Done: PR #35 merged; review lows only and the gate path accepted by the owner |
| 2026-12-09 | T2 `chore/gate-timeout`: gate and host-check deadlines with process-tree cleanup, `sh` lookup, failure tails, parser accepts both finding formats, `worker_review.py` into the repo with raw review printing, nightly diagnosis, MAP and logs; new tests in `checks/proposed/orchestrator/` only; worker review, full gate, push and PR. Vault: bookmark `scripts/worker_review.py` (why: it is the review path) | yes | yes, three conditions: additive only (no locked test changes), state the timeout values, full model names in plans | Done: PR #36 merged after 5 fix rounds past the cap, all owner-approved |
| 2026-12-09 | Publish #35 on raw gate results plus raw review lines (receipt path blocked by the parser) | yes | yes | Merged |
| 2026-12-09 | Parser fix, option A: keep the required `:line`, allow text after it (locked case pins no-line locations) | yes | yes, plus a format example in the prompt | Worked; one prose line still breaks the receipt |
| 2026-12-09 | Fix the medium with a per-run container label, then publish #36 on lows only | yes | yes; delete `chore/codex-orchestrator` | Merged; local and remote branch deleted |
| 2026-12-09 | Run the raw gate on #37 and skip the review tonight; decide next session whether end-of-session docs PRs are exempt from the review (rule 11) | owner-directed | yes | Raw gate on the final head, result in the PR; decision open |
| 2026-12-10 | Claude codes T3 while Codex is red | yes | yes, on Opus medium; label corrected to `low: Codex` (spend cap is not red) | T3 built by Claude |
| 2026-12-10 | End-of-session docs PRs exempt from the Vibe review | yes | yes, only for status/log files; AGENTS, PLAN and `.claude/commands/` changes keep the review | PLAN 52 in T3's PR |
| 2026-12-10 | Log the 3 nightly highs as false positives; no vault sync task yet | yes / no task | yes; plus a finding: the nightly should review only what is new | logged in findings |
| 2026-12-10 | Push `chore/claude-task-usage` and open the PR (2 accepted lows named in the body) | yes | yes | #38 merged |
| 2026-12-10 | Mutation check, 6 locks (5 `git mv`, 1 `git mv -f`), gates, push, PR (one list) | yes | yes; scratch .sh shown and deleted; log the hook finding | #40 merged; first Windows gate interrupted by the owner, rerun green |
| 2026-12-10 | Standard host tools (worker review, `gate --full` receipt, `--accept-finding`, `--docs-only`, Stop hook) | yes | yes with changes (exact `--accept-finding` by location; gate this PR with the old path; option C) | #41 merged; REVIEW CLEAN + GATE PASS |
| 2026-12-10 | `/review-gate` skill; PR (d) start | yes / go | yes with changes (fix rounds by the plan's coder; Scratch .sh column); PR (d) in a fresh session, d3 spec-free, Claude fixes mutation gaps | #42 open; `docs/plans/pr-d.md` |
| 2026-12-10 | PR (d) d1 design (points 1–7: code baked in, `main.py`, MemoryRunStore until d2, api env, test stage, deps, files shown in the diff) | yes | yes with changes (review must check `.dockerignore` and the Dockerfile; compare the worker's resolved compose before/after) | Done: worker identical (sha256) |
| 2026-12-10 | d2: migration 0002 option A (nullable `role`, `deadline`) | A | A; tests with d2, not d5 | Done |
| 2026-12-10 | `fakeredis[lua]` (dev, `lupa`) + its DECISIONS row | yes | yes | Done |
| 2026-12-10 | d5: `api-test` option A, files, commands 1–6, DECISIONS rows A–D | yes | yes with notes (state the main DB migration; Redis database 15 only, no FLUSHALL) | Done: main DB 0001+0002 (empty, nothing overwritten); db 0 untouched |
| 2026-12-10 | PR (d) locks (7 files, new `checks/locked/queue/`), path edits, re-review, gate, push, PR via `gh pr create` | yes | yes (stop at a commit if the session passes 90 % before the push; cleanup PR starts with the `test_auth_pg.py` URL fix as a `git mv -f`) | Done: #44 merged; GATE PASS a498846 |
| 2026-12-10 | Closeout: push `chore/end-session-2026-12-10c` and open its PR (docs-only, GATE PASS 96b4535); harvest alarm PR (d) session use | yes | yes; alarm real but expected (big Claude-only baseline), not false | Done: pushed, PR opened |
| 2026-12-11 | Twelve single-file replacements on `chore/github-master-base` (exact paths and commands in `runs/2026-12-11T2132_github-master-base/builder-handoff.md`), after four owner copies | yes, medium risk, no new vault bookmark | yes (12 Dec, steps 1–8: copies, locks, commit, Vibe review and gate with the #46 scripts, push, PR) | Owner ran the copies; Claude locked the 12 and runs review and gate from main detached at b0142ed |
