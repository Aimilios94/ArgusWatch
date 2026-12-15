---
description: Start an ArgusWatch build session: read the status, say where we stand and the next step, then wait for the user's OK
---
<!-- generated, do not edit | schema=1 | sha256=0c8c561676ccdd79065d840944db1b2c6cec58c6edc53d575ef7a33c4a9b3a0a -->

Start of a build session. AGENTS.md is already loaded; don't read it again.

Before reading branch facts, run `uv run --no-env-file python scripts/github_base.py` from C:\Projects\ArgusWatch. This permitted pre-OK fetch checks main, gate and the Codex clone. Require exit 0 and three lines ending in `local master: none, base = github/master: yes`. Stop on any failure. The clone has no remote or credentials. Its fetch source is the main checkout's refs/remotes/github/master. Create feature branches from refs/remotes/github/master.

1. Read, in this order:
   - `docs/learning/expertise/claude-builder.md`
   - `docs/STATUS.md`
   - your memory for this project (the `arguswatch-*` files in your memory folder)
   - `git log -10 --oneline --decorate`, plus `git status --short` and the current branch
   - the newest report in `runs/nightly/` (by file name; skip `last_run.log`). If it is from last night, note each finding.
   - Note this session's starting token overhead for `/end-session`: our part only (memory, skills, MCP, agents; cap 20,000, PLAN point 31) from the user's `/context` if they give it, otherwise an estimate of the auto-loaded files (characters of `CLAUDE.md`, `AGENTS.md`, `MEMORY.md` and `docs/STATUS.md`, divided by 4), marked "est.".
   - The label (PLAN point 45): each model green, amber or red from `runs/usage/latest.json` and the user's screenshots; `normal`, `tight: <models>`, `low: <models>`. A reached monthly spend cap only blocks paid overflow: it never makes a model red while its plan windows are green.
2. Record the session starting HEAD as the lesson baseline. Review pending IDs and dates in `docs/LESSONS.md` via `shared_core/lessons/index.md`. Bring due reviews and their proposed disposition into the session brief. Open `docs/PLAN.md`, `DECISIONS.md` or `MAP.md` only for the sections the next step needs, not whole files.
3. Reply in a few lines:
   - the label and which `/model` to use now: Sonnet 5.5 medium by default, Opus 5.5 medium for design-heavy sessions
   - run `uv run python scripts/usage.py codex` (writes only `runs/usage/latest.json`; allowed before the OK), then ask for the usage of every paid model and service on the list at the end of `docs/USAGE.md` that the user has not given, never just one (for the USAGE row and the mode). Claude session % and weekly % are asked whenever `usage.py` has no fresh `claude` section (the status line may not have run)
   - where we stand (branch, open PRs, what was last done)
   - nightly review findings, if any, each with your view: agree, disagree or unsure, and why
   - the next step, from `docs/STATUS.md`
   - the session plan (AGENTS rule 25): per task, agent + full model name + effort (e.g. `Claude · Opus`, `Vibe · Mistral Large 4`); per agent, its role in a few words (writes, reviews, parked, relays). Show it before starting any task and update it at every model swap
   - your questions, as one numbered list, each with a suggestion
4. From trusted main, save the same ordered session plan as `runs/session/plan-input.json`. Use `session`, `tasks` (each with numeric `id`, a few words of `text`, `state` set to `todo` or `current`, and `kind` set to `planned` or `extra`), and an empty `waiting` list. Include a known completion match where available: `pr` (number), `branch` with `gate` or `review` set to true, or the `codex_run` launcher run ID. Run `uv run --no-env-file python scripts/session_tasks.py start --file runs/session/plan-input.json`. Use the same script's `now N` to move the current task, `done N` for manual completion, `wait "text"` when a question needs the owner, and `clear` when the owner has answered all outstanding questions.
5. Wait for the user's OK before any other file change, write command, or next task.
