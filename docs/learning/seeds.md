# Seed map

Which build data seeds each future plan component, where it is collected and since when.
Every new plan item adds its row (AGENTS rule 15); Dot's 5-day review flags rows with "no data yet".
Written by the builder; cap: 150 lines.

| Component | Plan | Seeded by | Collected in | Since | Data |
|-----------|------|-----------|--------------|-------|------|
| Owner-only Claude project files | Build setup point 6, AGENTS rule 13 | fence breaches, reviewed in Dot's 5-day review | `docs/learning/approvals.md` | 13 Dec 2026 | no data yet |
| Fix-round limit | PLAN 57, AGENTS rule 29 | task kind, model, fix rounds, owner's choice and outcome | `docs/learning/fix-rounds.md` | 13 Dec 2026 | 2 rows, both before the rule |
| Autonomy lists | PLAN 56, AGENTS rule 28 | steps asked or done alone, problems, owner minutes per PR | `docs/learning/autonomy.md` | 13 Dec 2026 | first rows 13 Dec |
| Evals, golden set | Phase 3, items 27–28 | real bugs with the tests that caught them | `docs/learning/findings.md`, `checks/locked/` | locked tests week 1; findings 5 Dec 2026 | yes |
| Model router | Phase 2, item 19 | model and effort per task type; cost and fix rounds per run | `docs/learning/routing.md`, `docs/USAGE.md` | 5 Dec 2026 | routing yes; USAGE no rows yet |
| Hermes skills | Phase 6, item 53 | repeated procedures and their counts | `docs/learning/skill-candidates.md` | 5 Dec 2026 | yes |
| Context Optimizer | Phase 6 | session start tokens; expertise guides; MCP use | `docs/USAGE.md` (sessions), `docs/learning/expertise/`, `docs/learning/mcp.md` | 5 Dec 2026 (MCP from week 3) | no data yet |
| Minos | Phase 6 | reviewer checklist from real bug types; recommendations vs decisions | `docs/learning/expertise/reviewer.md`, `docs/learning/approvals.md` | 5 Dec 2026 | yes |
| MCP tools | MVP item 6 | calls, errors, fence refusals, cut results, `read_more` use, git call time, unused tools | `docs/learning/mcp.md` | week 3 | no data yet |
| Orchestrator comparison | Phase 3, item 31 | runs per orchestrator: fix rounds per model, usage, result | `docs/USAGE.md` | 5 Dec 2026 | no rows yet |
| Auto-approve | not in PLAN yet (low-risk relays after the MVP, v2 point 1) | recommendation, decision, outcome per question | `docs/learning/approvals.md` | 5 Dec 2026 | yes |
| Role cards | MVP (agent team) | per-role behaviour and limits | `docs/learning/role-notes.md` | 5 Dec 2026 | yes |
| Dot (remote hands, later the app's restricted API) | Build workflow v2, points 1, 14 | Dot's self-reports: suggestions accepted, resumes, relays, mistakes | `docs/learning/dot.md` | first 5-day review | no data yet |
| Applied build lessons | PLAN point 55, Step 4b | verified landings and dated dispositions | `docs/LESSONS.md`, `shared_core/lessons/applied.md` | 13 Dec 2026 | no data yet |
| Compliance and watchers | Phase 4, items 35, 39 | rule breaks and bug types; nightly findings | `docs/learning/findings.md`, `runs/nightly/` reports | nightly 3 Dec 2026; findings 5 Dec 2026 | yes |
| Budget mode and split then route | Build workflow, PLAN points 29, 30 | mode per run; split runs vs unsplit (fix rounds, tokens, euros) | `docs/USAGE.md` (mode column), `docs/learning/routing.md` | 6 Dec 2026 | no data yet |
| Usage and capacity data | Build workflow, PLAN points 42, 43 | limit readings per window; differences from the user's screenshots | `runs/usage/latest.json`, `docs/USAGE.md` | 7 Dec 2026 | yes |
| Capacity router (pilot) | PLAN point 45 | swaps, estimate vs real, limit stops, unused % at resets | `docs/learning/routing.md`, `docs/plans/capacity-routing.md` | 7 Dec 2026 | yes |
| Obsidian vault (user's viewer) | PLAN point 46 | which bookmarks appear in the recently-opened list; the user's answer after 2 weeks | the vault's `_me/opened.json` (local), `docs/learning/process.md` | 7 Dec 2026 | no data yet |
| Codex as orchestrator (pilot) | PLAN point 47 | sessions per orchestrator, gate passes, fix rounds, cost | `docs/USAGE.md`, `docs/learning/routing.md` | next session | no data yet |
| Mutation check before every lock | Build workflow, PLAN point 33 | survivors per lock, score before/after, Codex tokens | `docs/learning/process.md` (mutation table) | 6 Dec 2026 | yes |
| Start-token cap on our part; process-stop rule; gate newline check | PLAN points 31, 32, 34 | start tokens per session (our part), kills asked/unasked, WARN lines per session | `docs/USAGE.md` sessions table, `docs/learning/findings.md`, `runs/gate/warnings.txt` | 6 Dec 2026 | yes |
| Mode comparison | Build workflow, PLAN point 37 | cost, minutes, fix rounds and findings per mode | `docs/USAGE.md`, `docs/learning/routing.md` | 6 Dec 2026 | partly |
| Mode switching through Dot | Build workflow, PLAN point 39 | usage readings, switches and whether the user changed them | `docs/learning/routing.md` | 6 Dec 2026 | no data yet |
| Self-tuning mode threshold | Build workflow, PLAN point 40 | % at switch, ran out (paid €), unused % per week | `docs/learning/routing.md` | week ending 9 Dec 2026 | no data yet |
| Codex usage script | Build workflow, PLAN point 39 | usage readings and their age | its small file (not built) | next session | no data yet |
| Model test bench | later, after the MVP (PLAN point 38) | replay candidates: task, spec, base commit | `docs/learning/seeds.md` (below) | 6 Dec 2026 | yes |
| Model tracking per task and review | PLAN point 49 | gate passes, fix rounds, tokens, time per model and effort; real findings vs false positives per reviewer model | `docs/learning/routing.md` (Tasks, Reviews) | 8 Dec 2026 | yes |
| Review size warning and earlier splits | step-8 cleanup list | diff bytes and review seconds per PR | `docs/learning/routing.md` | 12 Dec 2026 | yes |
| Task launcher and recovery | Build step 5 PR 2 (#62) | refusals, timeouts, recovered or discarded runs, missing summaries per launch | `runs/task-launcher/`, `docs/learning/process.md` | 13 Dec 2026 | rehearsals only |
| Obsidian session dashboard | PLAN point 46 | Dashboard age and the trend in how often the owner asks what's next; reviewed at `/end-session` and in Dot's 5-day review; revert by turning off the scheduled task | `runs/vault/updates.jsonl` and closeout `next_asks` in `runs/session/closed/` | 15 Dec 2026 | no data yet |
| Launcher summary refusals | Step 5 launcher | Weekly count of summary-refused attempts grouped by rule, target 0; reviewed at `/end-session` and in Dot's 5-day review; revert to the previous launcher from git | Host `runs/task-launcher/<run-id>/state.json`, field `summary_refusal` | 16 Dec 2026 | no data yet |

## Replay candidates

One line per merged PR: task; spec path; base commit. Spec paths under `runs/` are local (gitignored).

- Nightly model findings capped at medium; mode comparison in `harvest_check`; `runs/2026-12-06T1817_nightly-medium-cap/spec.md`; 404fe62
- Mode switching through Dot (docs only); `docs/plans/mode-switch-proposal.md`; 0851808
- Mode threshold and Dot scope (docs only); `runs/2026-12-06T2000_mode-threshold/spec.md`; a85e6b9
- Usage script (#29); `runs/2026-12-07T2000_usage-script/spec.md`; base ecc0251.
- Capacity routing, docs only (#30); `docs/plans/capacity-routing.md`; base #29.
- Nightly per-part progress and timeout log (PR C); `runs/2026-12-07T2110_nightly-parts/spec.md`; base #30.
- Pilot host gate, review and publisher; `runs/2026-12-08T0108_pilot-host-publish/spec.md`; base 09a0785.
| Orchestrator choice | PLAN 47a | sessions per orchestrator, gate passes, fix rounds, cost, user steps | `docs/learning/routing.md` | 7 Dec 2026 | no data yet |
| Session plan | PLAN 50 | mismatches between planned and actual model/effort per task | `docs/learning/routing.md` | 9 Dec 2026 | no data yet |
| Gate deadlines and raw review tails | PLAN 51 (T2, `chore/gate-timeout`) | timed-out gate halves, unreadable reviews, tails shown | `docs/learning/process.md`, `findings.md` | 9 Dec 2026 | no data yet |
- Session plan and pilot closeout (#35); `runs/2026-12-09T2100_gate-timeout/spec.md`; base 576fc81.
- Gate deadlines and review fixes (#36); `runs/2026-12-09T2100_gate-timeout/spec.md`; base 773c39e.
| Lock commit review reuse | PLAN 54 | reused reviews per month from review records, reviewed at `/end-session` and Dot's 5-day review, revert = restore the previous scripts from git | `runs/host/<sha>/review.json` | 16 Dec 2026 | no data yet |
| Review exemption for end-of-session docs PRs | PLAN 52 | exempt PRs and their paths; bugs traced to one | `docs/learning/process.md`, `findings.md` | 10 Dec 2026 | no data yet |
| `/review-gate` skill | PLAN 54, `skill-candidates.md` | uses, review and fix rounds per use, accepted findings, failures by step, scratch .sh use | `docs/learning/skills.md` | 10 Dec 2026 | no data yet |
| Standard host tools | PLAN 54 | receipts per merged PR, accepted findings and resulting bugs, three base confirmations per start, stale-base reviews, attribution lines and empty PR bodies | `docs/learning/process.md`, `findings.md` | 10 Dec 2026 | no data yet |
| Git directory-rename detection off | PLAN 54 and rule 11 | locked-check failures after a merge, reviewed in Dot's 5-day review | `docs/learning/process.md` | 13 Dec 2026 | no data yet |
| Every surface | PLAN 53 | surface gaps per rule | `docs/learning/findings.md` | 10 Dec 2026 | 3 gaps (session plan) |
| Claude task counts | PLAN 52 (T3) | Claude tokens per task | `docs/learning/routing.md` | 10 Dec 2026 | 1 row |
- T3 review prose, Claude task tokens and rules (#38); `runs/2026-12-09T2356_t3-claude-task-usage/spec.md`; base 9a3a6a3.
- Mutation check and 6 locks (#40); `runs/2026-12-10T1820_mutation-locks/brief_mutation.md`; base 1efeeb5.
- Standard host tools (#41); `runs/2026-12-10T1905_host-tools/spec.md`; base e6ca51b.
- `/review-gate` skill (#42); `runs/2026-12-10T1950_skill-review-gate/summary.md` (no spec); base 60038e5.
- PR (d) api, PgRunStore, repo lock, AGENTS.md refusal (#44; Claude-only baseline); `runs/2026-12-10T2028_pr-d/spec.md`; base cee9ee0.
- Step 4a part1 (#49); `docs/plans/step4_shared_core_design.md` phases 4a.1–4a.2; base ea9ed01.
- Step 4a part2 (#51); same design, phases 4a.3–4a.4; base 797b1f5 (archive #50 has no code to replay).
- Step 4a part3 (#52); same design, phase 4a.5; base df45d71 (#48 was documents only).
| Shared build core and gate evidence | PLAN 55 | write and check runs, drift rate, missed stale files, owner-pending copies | local core-events.jsonl, docs/learning/process.md | 12 Dec 2026 | container baseline, host baseline pending |
| Offline pytest and Ruff in the Codex container | STATUS, small PR before 4b (owner, 12 Dec) | phases that need a fix for lint or tests after the coder finishes | docs/learning/routing.md | 12 Dec 2026 | 4a.2 to 4a.4 baseline: 3 of 3 |
| Scripted coder launch (`codex exec` wrapper) | STATUS cleanup list (owner, 13 Dec) | launch method, duration, blocked commands, fix rounds per Codex run; reviewed at `/end-session`; revert = launch by hand | docs/learning/routing.md | 13 Dec 2026 | first hand-launched run 13 Dec |
| Records in their own PR | Owner, 13 Dec (lesson L-20261213-04) | code PR diff size and review seconds | docs/learning/routing.md | 13 Dec 2026 | first records branch 13 Dec |
| Reset-aware Codex start rule (interim, until step 5) | PLAN 55 | % left, minutes to reset and usual cost per start; limit stops and idle waits | `docs/learning/routing.md` | 13 Dec 2026 | no data yet |
| Astra check on security PRs | PLAN 58 | findings per check that Vibe and mutation missed, false positives, tokens; reviewed at `/end-session` and in Dot's 5-day review; revert by removing point 58 and its rule 11 sentence | `docs/learning/routing.md` (Reviews) | 17 Dec 2026 | 3 checks: 20, 5 and 1 findings |
- #54; `runs/2026-12-13T1046_codex-container-checks/prompt.txt`; base 1110cd7.
- #55; `docs/plans/step4b1_brief.md`; base 735f8eb.
- #56; `docs/plans/guide_rename_brief.md`; base 615a20e.
- #57; `docs/plans/step4b2_brief.md`; base 615a20e.
- #61; `runs/2026-12-13T1945_step5-pr1/brief.md`; base ecdae16.
- #62; `runs/2026-12-13T2055_step5-pr2/brief.md`; base f9b023b.
- #64; `runs/2026-12-15T1800_step5-pr3/brief.md`; base 25e85e3.
- #66; `runs/2026-12-15T2200_obsidian-dashboard/brief.md`; base 34464df.
- #68; `runs/2026-12-16T1956_launcher-summary/`; base 4aeb58e.
- #70; `runs/2026-12-16T2040_gate-docs-list/`; base 850554e.
- Day and night lanes (PLAN 59, 18 Dec): `docs/plans/day_night_lanes_design.md`; data: per-day stage times, night green/flaky/failed counts, Codex idle time, waiting share; collected from L1 onward, nothing yet.
- Brief template and tiny session-ID PR (18 Dec): `docs/plans/brief_template.md`, `docs/learning/session-state-pr1-parked.md`; data: Astra findings and fix rounds per PR, earlier tests broken per fix run; collected from the next PR onward, nothing yet.
- Fix-round ladder (PLAN 61, 18 Dec): `docs/learning/fix-rounds.md` (round, effort, cause brief or work); data: rounds per PR, rounds that reach step (c), brief-caused rounds; collected from the next PR onward; first rows already: quick check (1 round, brief cause).
- Owner commands (PLAN 62, 19 Dec): `docs/learning/roadmap-additions.md` (Option C known limits); data: agent runs of the lock helper commands (target 0), owner minutes per lock; collected from the next lock onward, nothing yet.
