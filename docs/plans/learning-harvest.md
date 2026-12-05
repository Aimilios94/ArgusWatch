# Learning harvest PR (`chore/learning-harvest`)

Approved by the user on 5 Dec 2026 (items 1–10 as proposed, plus: the Stop hook's Copy-Item only after PR (c) merges; item 11 HARNESS CHANGES; item 12 "My minutes"). Items 13 (seed map, `docs/learning/seeds.md`), 14 (MCP learning hook, `docs/learning/mcp.md`) and 15 (Dot self-reports, `docs/learning/dot.md`) added the same evening. Built in `C:\Worktrees\ArgusWatch-learning` from `master`.

## Order
1. Now (done): seed `docs/learning/` and `docs/USAGE.md`; `scripts/gate.py` (+ `.sh`, `.ps1`), `scripts/build_prompt.py`, `scripts/linux_tests.sh` arguments; the Stop hook staged in `runs/patch/` (gitignored); four proposed tests (68 cases); `/start-session` and `/end-session` edits; Vibe review (anonymous prompt) and re-check.
2. After PR (c) merges: rebase on `master` (`scripts/linux_tests.sh` add/add: keep this branch's version, a superset); apply the shared-file text below; the user's one Copy-Item for the hook and the settings `Stop` entry; run `scripts/gate.sh` (must PASS on both systems); one lock question (`mkdir checks/locked/learning`, `mkdir checks/locked/scripts`, four `git mv`); push and PR.

PR (c) keeps today's tools until it is merged.

## Shared-file text (apply after the rebase)

### docs/PLAN.md, Build workflow v2
- Point 14: "once a week" → "every 5 days"; add: "It reports the top 3 promotions (from `docs/learning/process.md`), checks the expertise files, the reviewers' catch rates (`docs/learning/findings.md`), `docs/learning/approvals.md` (agreement rate, bad yeses) and `docs/learning/mcp.md` (from week 3), and flags seed-map components with no data yet (`docs/learning/seeds.md`); every 4th review asks whether the harvest is worth its cost. Each review ends with a short "Dot self-report" (suggestions made and accepted, resumes done/missed/failed, relays, mistakes), which the builder copies into `docs/learning/dot.md` at the next `/end-session` (Dot stays read-only). Revert rules: low acceptance (under half over two reviews) → shrink Dot's review checklist; a failed or missed resume → back to manual resumes until the user re-approves."
- Point 17: add: "Every approval question states Recommended (yes/no), Why (one line), Risk (low/medium/high) and what happens on a no (since 5 Dec 2026). Logged in `docs/learning/approvals.md`."
- Point 20: "Routine steps (check gate, …)" → the check gate is `scripts/gate.sh` / `scripts/gate.ps1` (one command, one result line), replacing the Sonnet gate subagent.
- New point 23, **Learning harvest (5 Dec 2026):** `docs/learning/` holds `findings.md` (bug, type, catcher, fix), `skill-candidates.md` (count; at 3 a draft is due, the user approves it), `role-notes.md`, `routing.md` (model and effort per task type), `process.md` (each promotion with its expected effect, measured after 3–5 runs, reverted if no gain; the HARNESS CHANGES log) and `approvals.md`; `docs/USAGE.md` has one row per run (with "My minutes", the user's rough minutes) and the sessions' starting token overhead. `/end-session` adds capped lines (3 per file per session, 150 lines per file). Expertise guides (`docs/learning/expertise/codex.md`, `reviewer.md`; 40 lines / 3,000 characters) go first in every Codex and Vibe prompt; `codex.md` is updated after each Codex run, `reviewer.md` when `findings.md` gets a new bug type. Every session that changes the harness (rule, hook, script, expertise file, skill, promotion, model or effort, revert) ends its `/end-session` summary with HARNESS CHANGES: one line each, "name: before → after; how it helps; how it's measured", logged in `process.md` too.
- New point 24, **Stop hook (5 Dec 2026):** `.claude/hooks/stop_gate.py` blocks a final message that claims finished work ("ready to merge", "ready for review", "PR is ready", "task done", "all done", "done and verified") unless `runs/gate/last.json` says PASS on a clean tree of the same checkout for HEAD (or only bookkeeping files changed since) and nothing is uncommitted. It never blocks twice in a row and allows the stop if it fails itself. Blocks are logged in `runs/gate/stop_blocks.log`.
- New point 25, **Anonymous reviews (5 Dec 2026):** reviewers and judges see "Model A/B/…", never model or tool names: `scripts/build_prompt.py --for reviewer|judge` replaces them in the guide, brief and attachments (code stays verbatim) and keeps the key in the run folder.
- New point 26, **Learning hook (5 Dec 2026):** every new feature, process, agent, tool or add-on (build or app) ships with its learning hook: what it records, where (`docs/learning/` or `docs/USAGE.md`), how its effect is measured, who reviews it (Dot's 5-day review) and how it is reverted if it doesn't help. Every new plan item also adds its row to the seed map (`docs/learning/seeds.md`: which build data seeds it, where it is collected, since when). A proposal without these is incomplete; skipping one needs the user's OK.
- New point 27, **MCP learning hook (5 Dec 2026, active from week 3):** `/end-session` summarizes the MCP server's call log into `docs/learning/mcp.md`: calls and errors per tool, fence refusals, cut results and `read_more` use (to tune the 4,000-character limit) and unused tools; counts and tool names only. Dot reviews it; changes to tools or limits go through tests and the user's yes. The call log itself is a week 3 code item (tests, user's yes).

### docs/PLAN.md, later notes
- Week 4 (self-building milestone): the phased build pipeline as code (spec → tests → code → gate → review → PR as one script).
- Week 6 / Phase 3: the collaborate pattern (two agents on one task with a shared scratchpad).
- Phase 3, after evals exist: best-of-N (N candidates, the eval picks).
- Phase 2 item 22: structured JSON reports from Vibe and Codex (schema-checked findings and run reports).
- Phase 2 (Minos): the approvals card shows Minos's summary plus the orchestrator's view (Recommended, Why, Risk, if no).

### AGENTS.md
- Rule 14: append "Each question states Recommended (yes/no), Why (one line), Risk (low/medium/high) and what happens on a no; log it in `docs/learning/approvals.md`."
- New rule 15: "Learning hook: every new feature, process, agent, tool or add-on (build or app) ships with what it records, where (`docs/learning/` or `docs/USAGE.md`), how its effect is measured, who reviews it (Dot's 5-day review) and how it is reverted; every new plan item adds its row to `docs/learning/seeds.md`. Without these a proposal is incomplete; ask the user before skipping one."
- New rule 16: "Harness changes: a session that changes a rule, hook, script, expertise file, skill, promotion, model or effort, or reverts one, ends its `/end-session` summary with HARNESS CHANGES (one line each: name: before → after; how it helps; how it's measured) and logs the same lines in `docs/learning/process.md`."
- Commands: add `Gate: sh scripts/gate.sh (or scripts\gate.ps1)`.
- Pointers: `Learning → docs/learning/ (expertise guides go first in Codex and Vibe prompts via scripts/build_prompt.py)`.

### DECISIONS.md (one row each, 2026-12-05)
1. Learning harvest files and caps (point 23). 2. `docs/USAGE.md` with "My minutes" and session overhead. 3. Stop hook (point 24), installed after PR (c). 4. Anonymous reviews via `scripts/build_prompt.py` (point 25). 5. `scripts/gate` replaces the Sonnet gate subagent (point 20). 6. Expertise guides in every Codex and Vibe prompt. 7. Dot's review every 5 days with the harvest checks (point 14). 8. Approval format (rule 14, point 17). 9. Learning-hook rule (rule 15, point 26). 10. HARNESS CHANGES section (rule 16). 11. Seed map `docs/learning/seeds.md` (rule 15, point 26; Dot flags empty rows). 12. MCP learning hook `docs/learning/mcp.md` (point 27, from week 3). 13. Dot self-reports in `docs/learning/dot.md` with the two revert rules (point 14).

### MAP.md
`docs/learning/` (harvest files, `expertise/`), `docs/USAGE.md`, `docs/plans/learning-harvest.md`, `scripts/gate.py` + `gate.sh` + `gate.ps1`, `scripts/build_prompt.py`.

## Learning hooks of this PR
| Item | Records | Where | Measured by | Revert if no gain |
|---|---|---|---|---|
| Harvest | catches, candidates, routing, usage | `docs/learning/`, `docs/USAGE.md` | Dot's every-4th review: lines written vs promotions that paid off | drop the `/end-session` steps |
| Stop hook | each block, and whether it was false | `runs/gate/stop_blocks.log`, summarised in `process.md` | false blocks per 5 days | remove the `Stop` entry |
| Anonymous reviews | finding acceptance rate | `findings.md` | before/after over 3–5 runs | stop replacing names |
| Gate script | gate time, Claude tokens per gate | `docs/USAGE.md` | vs about 50k tokens per gate with a Sonnet subagent | back to the subagent |
| Expertise guides | Codex fix rounds per part, repeated bug types | `docs/USAGE.md`, `findings.md` | 3–5 runs | stop including them |
| Approval format | agreement rate, bad yeses | `approvals.md` | Dot's 5-day review | back to the plain format |
| Seed map | components and their data | `seeds.md` | components still without data at each 5-day review | drop the rule-15 seed row |
| MCP learning hook | per-tool calls, errors, refusals, cuts, `read_more` use | `mcp.md` | limit or tool changes it led to, after 3–5 sessions | stop the `/end-session` MCP step |
| Dot self-reports | suggestions accepted, resumes, relays, mistakes | `dot.md` | acceptance rate; missed or failed resumes | shrink Dot's checklist; manual resumes |
