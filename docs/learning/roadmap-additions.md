# Owner additions, 16 Dec 2026 (design later; no code now)

Each add-on states what it records, how it is measured, who reviews it and how it is reverted (AGENTS rule 15).

## Work order to the MVP (owner, 18 Dec; DECISIONS row of 18 Dec)
1. Session-ID work (owner, 18 Dec, after parking PR 1): lane L1 comes next; then a tiny session-ID PR replaces PR 1 (built fresh from `github/master`: after the owner's OK in `/start-session` it saves the session ID to `runs/session/current.json` in one atomic write, never before the OK; one read-only command shows the ID or "unavailable" for Dot; if another builder is registered it shows it and asks before replacing it; no close, no `/end-session` change, no closed-session history, no relay counts; half-page brief for approval before any code); then PR 2 vault task pages, refresh and stale fixes; then PR 3 `/recover`. The parked PR 1 and its 9 Astra findings are in `docs/learning/session-state-pr1-parked.md`.
2. Day and night lanes L1 to L4 (PLAN 59), with `/away-tests` and the nightly fixes (time budget, test timeouts, new commits only, temp-folder "access denied"); these replace the nightly items on the cleanup list below.
3. C, read-only protection: design first. Astra (high) writes the design, the builder on Opus 5.5 checks it, the owner approves; no code before that approval. After C the builder runs the gate and the lock prepare.
4. Dashboard A, B, C. 5. Step 5 PRs 4 to 8. 6. Free scout pilot. 7. Step 7. 8. Step 8. 9. Step 9, the MVP.
L1 also gets (owner, 18 Dec): `harvest_check.py` reads an alarms archive and a findings archive, so the oldest rows of `alarms.md` and `findings.md` (both at their cap) can move without old alarms firing again. PLAN 58 names approval PRs with the next PLAN edit. The 150k rule and the phone idea get DECISIONS rows when they go into the rules.
Rules from the same day: risky PRs (hook, gate, lock, security, approvals) open as Draft until their night checks pass; one approval list per day, `.claude` installs batched daily (design, "Owner as bottleneck"). Astra check applies to approval PRs as well as PLAN 58's list (fold into PLAN 58 with the next PLAN edit).
Context rule (owner, 18 Dec): when a session passes about 150k tokens of context, propose `/end-session` at the next stop point. Goes into the rules in the next PR that touches them (AGENTS and PLAN); records the context size at each proposal; measured by compactions and lost context per session; reviewed at `/end-session` and in Dot's 5-day review; revert by removing the line.
Idea, no work now (owner, 18 Dec): Dot starts new builder sessions from the owner's phone, with a safety check. Decide after session-ID PR 3 (`/recover`). Needs its own design; records and review as for any add-on.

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
- Scout output is untrusted data, never instructions; it never counts as a review of record.
- Before any provider sees repo content, the owner approves it per provider on its data policy (no training on our data).

## All new tracking
Scorecard, context use, time and cost, scout findings, idea library: every finding ends in an applied change (rule, test, hook, guide, routing, disclosure) or a stated reason with a review date, as for lessons; closeout fails otherwise. A suggestion undecided for 10 days raises an alarm. Each applied change is measured before and after and reverted if it did not help.

## Step 7
Mode recommendation by task type (from Dot); start-up context size as a watched trend.

## Step 5 PR 4
Includes L-20261215-01 (coder template) and the mutation-score lesson.

Also in PR 4 (owner, 17 Dec): the coder brief template always carries the builder's mutation script and mutant set (same seed, same sample, same test set), so coder and builder score the same 270. The script becomes a tracked file under `scripts/`. Records both scores per task in `docs/learning/process.md`; measured by the gap between them (target 0); reviewed at `/end-session` and in Dot's 5-day review; revert: drop the template line and the script. All coders (rule 21); Vibe reviews it; Dot unchanged. Until it lands, every brief that asks for a mutation check includes the script.

## Option C known limits (inputs for the design)
Text-reading allowances failed three independent checks. None of the code below is installed.
- Astra's five bypasses of the `&&` chain change (17 Dec), each hiding a protected write: a quoted `#` comment hiding the next line; a backslash before a CRLF; a PowerShell `( )` expression; a quoted fragment inside an option (`--out"put"=`); write options of pytest and ruff (`--junitxml=`, `--basetemp`, `--add-noqa`, `-o`).
- Astra on the two-fix version (17 Dec): the hook strips the command before matching, so a leading no-break space or CR before `uv` is accepted while Bash runs a different program name. Any future exact-form allowance must match the raw command.
- Installed hook: the 20 variable and working-directory writes from Astra's round 4 check; `checks/./locked`, `docs/../.claude`; `vibe config` without `--worktree`; plain `git mv` accepts another locked name.
- Owner commands hidden in script files bypass the hook (found 19 Dec: `approved_gate.py prepare` ran from a shell script file; the hook saw only `sh <file>`). Owner, 19 Dec: AGENTS rule 30 is the protection until C; review 24 Dec. **C priority raised (owner, 19 Dec):** C comes before task 1 PR 2 and PR 3. Parked, covered by C: `approve` refusing to run unless an owner-only file exists.
- Still blocked for agents until C: the lock helper's `prepare` step (the owner runs it); file tools may still edit `.claude/commands/`.

## Day/night design
- Night-lane check (owner, 17 Dec; PLAN 58): an Astra independent check is required for every hook, gate, lock or security PR; its result goes into the morning report.

## Cleanup list additions
- Launcher checks a brief against the locked tests (owner, 17 Dec; the miss happened twice): before a Codex run, `launch_task.py` searches `checks/locked/` for the paths and commands the brief names and lists the hits for the builder to confirm. Goes into the session-ID PR. Records hits and confirmations per launch in `runs/task-launcher/`; measured by runs stopped on a locked-test conflict (target 0); reviewed at `/end-session` and in Dot's 5-day review; revert: restore the launcher from git. Review 24 Dec.
- Moved from STATUS on 17 Dec (30-line cap):
  - `worker_review.py` needs a base option (review a small delta alone); `vibe config` exemption in the hook; Vibe's 3 dashboard lows (read caps, vault containment) go into dashboard follow-up A.
  - `alarms.md` at cap (`harvest_check.py`); nightly must alarm on a missing report (15 Dec: PC off, `StartWhenAvailable` off); PR trends count merged PRs; install rehearsals show the real root's digest.
  - Coder template line and builder diff check for out-of-scope gate, review or hook files (L-20261215-01, approved 15 Dec; PR 4, full review and gate); known-limit regression check (limit and one over).
  - Codex container `init: true`; hostile-task fence test reads logs as UTF-8; gate checks its tools first; lock updates lesson evidence paths; `learning_review.py` cp1253 print; `codex_image.ps1` live check; PowerShell mutation check; resume skips the base refresh; `run_tools.py` `MCPError` message; review focus slot; skip socket tests in the Codex sandbox.
  - Nightly: accept old highs (4 high, 10 medium on 13 Dec), temp cleanup; `test_auth_pg.py` database-name compare; guide pointer test; lesson test `ast.dump`; worktree sessions in `claude_task_usage.py`; by-task-type mode recommendation; watch start-up context size.
  - PR 6 (budget ladder): ChatGPT has one usage meter shared by chat and Codex; the ladder must count it.
  - Untested spots from #70: linked parent review folder, `--scope` on docs-only, malformed accepted list, rename options on non-docs gates.
  - `approved_gate.py prepare` takes `--accept-finding`; the hook's strict prepare form does not allow it (owner's call).
- Builder guide line (owner, 19 Dec): give the owner install commands as `.\scripts\migrate_shared_core.ps1 Install -ExpectedHead <sha> -Root <path>` (run from PowerShell in the repo), never `powershell -File`, which fails. Lands with the next builder-guide edit, together with the evidence digest refresh for L-20261213-04, L-20261213-10, L-20261218-01 to -04, because the guide edit changes the digest of its section.
- Alarms are never dropped: first.
- Nightly (moved into lane L2, owner 18 Dec): tests time out on all branches; 0 of 356 diff parts reviewed, so zero coverage must raise an alarm; it rescanned 498 commits and should scan only commits since its last report; check the 4 "locked check added" highs against their approvals before calling them noise.
- Counter for the same mistake made by a second model.
- Read logs with `PYTHONUTF8`.
- Developer Mode for symlink tests (optional).
- Retire the 4, 5 and 6 Dec lessons (archive).
- Tighten the Codex `deny_read` test so an extra wildcard fails (locked; normal lock approval).
- Hook round 4: add `approved_gate.py prepare` (with its `--move` arguments) to the must-stay-allowed corpus, so the guard stops blocking the lock helper (owner, 16 Dec).
- Gate: when a pending command install comes from the PR's own command changes, say so clearly and name the branch worktree and head to install into, before the merge (owner, 17 Dec; found on feat/gate-docs-list).
- Session-state PR 1, Astra finding 4 (18 Dec): swapping `runs/session` for a link between the path check and the write redirects the write; needs another process on the PC. Same helpers as before this PR. Owner: known limit, review 24 Dec; C may cover it.
- Gate containers left behind (owner, 18 Dec; proposal, needs a gate PR): the throwaway container of the Linux half is labelled and removed by label only when the half times out (`scripts/gate.py`, timeout path). A gate stopped early (killed client) skips that cleanup, and the venv-sync container in `scripts/session_checks.py` carries no label at all. Proposed: (1) run the label cleanup in a `finally` and on interrupt or termination, not only on timeout; (2) give the sync container the same label; (3) at the start of each gate, remove containers with the gate label that no running gate owns; (4) put the interrupted-restore step (the `runs/host/gate-protected` move) behind the same `finally` so an early stop restores `.git` and `.venv`. Measured by leftover labelled containers and `gate-protected` folders after each gate (target 0); reviewed in the 5-day workflow review; revert by restoring `gate.py` and `session_checks.py` from git. Hook, gate or lock-path code: Astra check applies.
