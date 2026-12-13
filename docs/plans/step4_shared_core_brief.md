# Step 4 brief: shared core + applied lessons

For: Codex, as designer and then coder. Owner's scope, 12 Dec 2026. Branch: `feat/shared-core`.

## Budget line (first, before any work)

Every Codex run starts a job only if at least 30% of the 5h window is left; otherwise stop and ask the owner. This holds until step 5 replaces it. Read the window with `/status` or from your launch prompt. If the reading is unavailable, stop and tell the owner. The host runs `uv run python scripts/usage.py codex` just before a launch and puts the reading in the prompt.

## Models

- Design only: `gpt-6.3-astra`, high.
- Implementation: `gpt-6.2-sol`, medium.

Both are passed explicitly in the launch command. First deliverable: `docs/plans/step4_shared_core_design.md`, committed. Then stop. Implementation starts after the owner approves the design.

## Scope

a. One role-based shared core (roles: builder, coder, reviewer, relay) that holds all rules, lessons, skills, commands, hooks and progressive-disclosure levels.
b. A roster file that says which model fills which role. Swapping a model (e.g. Vibe → Grok) is one roster line plus a small adapter; the new model inherits everything.
c. A generator script that builds every entry file from the core (CLAUDE.md, the Codex prompt, the Vibe prompt, the Dot checklist). Generated files are never hand-edited and carry a "generated, do not edit" header.
d. A gate check: the gate fails if any roster model's generated files are stale.
e. Applied lessons: every `/end-session` lesson ends in a real change (rule, expertise, skill, test or hook) in the shared core for all models, unless the owner says it is model-specific or a reason is written down. A lesson with no change raises an alarm.
f. Reviewer-gap fixes:
   - model tags on lessons, and a new `docs/learning/expertise/claude-builder.md`;
   - `scripts/harvest_check.py` trend alarm (median of the last 5 vs the previous 5);
   - recurring bug type alarm (3 or more);
   - a "worked well" line (passed the gate first time, 0 fix rounds);
   - obsolete lines retired as `RETIRED <date>: <reason>` into an archive file;
   - every 4th Dot review lists unused `docs/learning/` files;
   - lost hook data alarm: count failed core-event writes and alarm when any happen (owner, 12 Dec; the gate and generator keep only warning).
g. A self-learning hook for this add-on: what is recorded (generator runs, stale detections, lessons applied vs alarmed), how it is measured, where it is reviewed (`/end-session`), and how it is reverted (revert the roster or core commit). AGENTS rule 15 also requires Dot's 5-day review and a row in `docs/learning/seeds.md`.
h. Fences stay: agents do not edit `checks/locked/`, `.claude/` or `.vibe/`. Every change there is a proposal the owner applies (see "Owner commands"). For this step that includes `.claude/commands/`, although AGENTS rule 13 normally allows it. New locked tests follow the lock flow: proposed tests → Codex mutation check → one approval listing each `git mv -f`.
i. Out of scope for agents: the Obsidian pages (roster/core page, applied lessons, 5h-window % on `_live/usage.md`, alarms bookmark). List them as owner follow-ups for the 21 Dec vault check.

## Owner commands (lesson from #47)

Any command the owner must run (migrating AGENTS, CLAUDE or prompt files, copying into fenced folders) ships as a `.ps1` file that the owner runs by name. Codex writes it in the container. After review, the builder runs its dry run on a temporary copy on the Windows host before the owner runs the approved installs and corresponding `Copy-Item` operations through the named procedure.

## Where things are now (starting points, check them)

- Entry files and prompts: `CLAUDE.md` (imports `AGENTS.md`), `AGENTS.md`, `docs/prompts/codex/`, `scripts/build_prompt.py`, the Vibe prompt in `scripts/session_checks.py`, `docs/learning/dot.md`.
- Commands, hooks, settings (fenced): `.claude/commands/`, `.claude/hooks/`, `.claude/settings.json`, `.vibe/config.toml`.
- Lessons and alarms: `docs/LESSONS.md`, `docs/learning/`, `scripts/harvest_check.py`.
- `backend/app/agents/cards/` are the product's role cards.

## The design must answer

1. Where the core and the roster live, and their format.
2. Which files are generated and which stay hand-written, including whether `AGENTS.md` is generated or a source.
3. How generated output reaches fenced folders, and how the staleness check treats a file the owner has not applied yet.
4. Which existing tests and limits constrain the generated files (size caps, required text), and which locked tests would need proposed replacements.
5. What the progressive-disclosure levels are.
6. How step 4 relates to `backend/app/agents/cards/`.
7. How each change applies to Claude Code, Codex, Vibe and Dot (AGENTS rule 26).

If the scope or `docs/PLAN.md` does not decide something, list it as a question for the owner. Do not guess.

## Repo rules that bind this step

- A rule change updates `docs/PLAN.md` in the same PR; `MAP.md`, `AGENTS.md` and role cards stay true (rule 6). `DECISIONS.md` rows are shown to the owner before they are added.
- 4a's `docs/PLAN.md` update includes the 30% Codex budget rule (see "Budget line").
- The work is not on the MVP list (rule 8); the owner ordered it. Record that with the plan change.
- Your code runs on the host only after its review.
- No AI attribution in commits, PR text or comments.

## PR split (owner decided, 12 Dec)

One `gpt-6.3-astra` design run covers 4a and 4b. `gpt-6.2-sol` implements 4a, then 4b.

Step 4 lands in this order, because the branch diff passed the 200,000-character review cap (owner, 12 Dec). Branches are created from `github/master` with `git switch --no-track`:

1. **4a-docs** (merged, #48): the plan documents.
2. **4a-part1** (merged, #49): phases 4a.1 and 4a.2.
3. **Archive:** the older `process.md` rows moved to `process-archive.md`, on `chore/process-archive`.
4. **4a-part2:** phases 4a.3 and 4a.4, on `feat/shared-core-part2`; merged after the archive.
5. **4a-part3:** phase 4a.5, on `feat/shared-core-part3`, created after part2 merges.
6. **Codex container:** pytest and Ruff offline, a small PR after 4a merges.
7. **4b.**

`feat/shared-core` stays as a local branch until all of 4a is merged.

- **4a:** a, b, c, d, h; the generator-run and stale-detection part of g; the plan, map and decision updates. It moves existing content into the core without changing any rule.
- **4b** (after 4a is merged): e, f; the applied-vs-alarmed part of g. It adds new behaviour and its tests.

List the item i follow-ups in the PR that makes each page relevant.

## Phase templates

One phase per Codex session. Fill in N and `<sha>`.

### Codex template

```text
Role: coder. Model: GPT-6.2 Sol medium.
Budget check first: if less than 30% of your 5h window is left, or you can't read it, stop and ask the owner.
On the branch the PR split names, do the Codex steps of phase N of docs/plans/step4_shared_core_design.md, and only that phase. Run the phase's Codex tests in the Codex container. Ruff and any Windows-only test: never on the host; report them as not run. Commit with a plain message. No network, never read .env, don't touch fenced paths, no AI attribution lines. Then stop and report: commit sha, tests result, 5h-window % left, anything that didn't go as the design says. List the changed files and counts from git diff --stat, never from memory. Report skipped tests as skipped, and say where each test ran.
```

### Builder template

```text
Codex finished phase N of step 4 at commit <sha>. Fetch it into main the #47 way. Confirm only the planned files changed and there are no attribution lines; your git diff --stat is the source of truth for the file list. Obtain independent review, then rerun the phase's tests on the host and complete any named builder handoffs. Bring the Codex clone up to date. Report pass/fail in a few lines. Don't push. Records (briefs, routing, approvals, process and their archives) go in their own records PR by default, never in a code PR.
```

Under AGENTS rule 11, Codex runs its tests and mutations in its container. The builder reruns them on the host after review and runs PowerShell rehearsals on a temporary copy at that point. The builder performs the named `git mv -f` operations only after the owner's explicit OK.

The reviewer and relay need no template: the reviewer keeps the standard review script, and the relay only passes on approvals.

### Self-learning hook for the templates

- **Recorded:** each phase in `docs/learning/routing.md`: phase, sha, pass/fail, fix rounds, 5h window % used. Move older rows to `routing-archive.md` before the file passes 150 lines.
- **Measured:** failures and retries per phase.
- **Reviewed:** at `/end-session`, and in Dot's 5-day review (AGENTS rule 15).
- **Changed or reverted:** a template that caused failures or retries is changed. If the change made things worse, go back to per-phase prompts.
