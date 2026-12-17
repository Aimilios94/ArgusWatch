# Owner additions, 16 Dec 2026 (design later; no code now)

Each add-on states what it records, how it is measured, who reviews it and how it is reverted (AGENTS rule 15).

## Rules for the next PRs
- Efficiency, all models, effect measured: one full gate per PR at the end (quick checks between); one Vibe review on the final head only; none on docs-only PRs; mutation checks on changed lines only.
- The coder's own mutation check reaches at least 90%, on the same mutant set or size as the builder's (about 260), and reports the count.
- The builder checks a brief's stop conditions against the locked tests before launching.
- Before any guard is installed, a corpus of real commands that must stay allowed is run.
- Hook round 4: Sol writes, Astra medium only does the independent check (owner yes; ask again only if role, effort or model changes). Log Sol against Astra.

## Dot update (session task 1)
Generated relay checklist; Dot replies with the digest acknowledgement. Since Dot's revision 7 (12 Dec): rules 28 and 29, reset-aware start, budget ladder, ChatGPT and Codex share one meter (Dot keeps chats short). Also: where Dot's 3 accepted suggestions of 14 Dec went, next review 19 Dec 09:00, one line on these additions.

## Dashboard follow-ups
- A: clean the alarms (no pipes), remove the duplicate title, short timestamps.
- B (scripts only, no model): time and tokens per task and PR (build, test, review, gate, waiting), estimates per task, "all done ≈"; budget forecast per model, flaky tests, cost per PR, leftovers (old branches, worktrees, runs); version and policy watch (models, CLIs, free-tier limits); Windows toasts; team page.
- C: suggestions page, moved tasks, library index (lessons archive, retired rules, idea library). Archive, never delete, except duplicates and noise.

## Context tracking (with B)
All session long, for progressive disclosure: start-up tokens and which files, context added per task, re-reads, files read but unused, end size, compactions. Source: Claude Code local session history and Codex run logs (read-only script, no model). Page `_live/10 Context Use.md`. The builder proposes disclosure changes (load on demand, summarise, split, archive); the owner decides; measure before and after. The scout may add analysis later.

## Agent scorecard
Every 5 days, `_live/09 Agent Scorecard.md`: per agent and task type, a score from numbers (first-try gate pass, fix rounds, real catches and false alarms, time against estimate, tokens, brief compliance) plus a few words "why" and "improve". Numbers come with B; notes from the free scout once piloted. Scores feed routing proposals (owner decides) and step 7. Example: "Codex (Sol) · coding · 7/10 · fast, first tests thin · improve: self-check".

## Idea library
`docs/learning/ideas/`: one short entry per find (repo, strategy, skill, command, disclosure trick, harness idea): source, what it is, how it could fit, effort, risk, status (new, tried, adopted, or rejected and why). A small index the builder and orchestrator search before designing. Untrusted until the owner reviews it; adopted ideas go through the suggestions page. Page `_live/11 Idea Library.md`.

## Available-tools catalog (with C)
For builder, Codex, Vibe, Dot and scouts. One line per approved skill, command or script: name, purpose, when to use it, which agents may use it. Agents see only the short list at start and open the full text when a task needs it. Only owner-approved items; suggestions stay in the idea library, marked untrusted. Codex briefs point to the lines that fit. Installs in `.claude/` still go only through the owner's install script. Record each use per agent and task, whether it helped (time, fix rounds, gate pass), and items unused for 30 days; propose those and unhelpful ones for archive; the owner decides.

## Free scout pilot (after step 5 PR 8)
- A: nightly scout on a free model, new commits only, plus drift, unused files, skill candidates, progressive disclosure, command and skill use, lesson effect and wasted time, all to the suggestions page. Headless in a container, read-only, no code, never a review of record. Writes scorecard notes and fills the idea library.
- B (only if A pays off): specialist scouts in the roster, each with one task type and its own skill and tool allowlist (web research, docs lookup, read-only repo search, log reading), called on demand by owner or builder; free models, read-only, short report plus link. Web results are untrusted; found skills are never installed without the owner's review. Record uses per scout, savings against briefing cost, answer used or not; propose removing unhelpful ones.
- Before any provider sees repo content, the owner approves it per provider on its data policy (no training on our data).

## All new tracking
Scorecard, context use, time and cost, scout findings, idea library: every finding ends in an applied change (rule, test, hook, guide, routing, disclosure) or a stated reason with a review date, as for lessons; closeout fails otherwise. A suggestion undecided for 10 days raises an alarm. Each applied change is measured before and after and reverted if it did not help.

## Step 7
Mode recommendation by task type (from Dot); start-up context size as a watched trend.

## Step 5 PR 4
Includes L-20261215-01 (coder template) and the mutation-score lesson.

## Cleanup list additions
- Alarms are never dropped: first.
- Nightly: tests time out on all branches; 0 of 356 diff parts reviewed, so zero coverage must raise an alarm; it rescanned 498 commits and should scan only commits since its last report; check the 4 "locked check added" highs against their approvals before calling them noise.
- Counter for the same mistake made by a second model.
- Read logs with `PYTHONUTF8`.
- Developer Mode for symlink tests (optional).
- Retire the 4, 5 and 6 Dec lessons (archive).
- Tighten the Codex `deny_read` test so an extra wildcard fails (locked; normal lock approval).
- Hook round 4: add `approved_gate.py prepare` (with its `--move` arguments) to the must-stay-allowed corpus, so the guard stops blocking the lock helper (owner, 16 Dec).
- Gate: when a pending command install comes from the PR's own command changes, say so clearly and name the branch worktree and head to install into, before the merge (owner, 17 Dec; found on feat/gate-docs-list).
