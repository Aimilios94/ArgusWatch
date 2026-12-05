# MAP

One line per folder: what is there and where to look. Only paths that exist.
Entries marked (local) are git-ignored and skipped by the path check. From MVP item 17, CI fails if any other path here is missing.

- `AGENTS.md`: stack, rules, test command, pointers. Read first.
- `DECISIONS.md`: locked decisions and the log of changes.
- `docs/PLAN.md`: the full plan and the only master copy (since 4 Dec 2026); any rule change updates it in the same PR. Open only the section a pointer names.
- `docs/STATUS.md`: where the build stands, the next step, what waits for the user. Written by /end-session, read by /start-session.
- `docs/LESSONS.md`: one-line lessons from past sessions (date · what happened · what to do next time). Written by /end-session.
- `docs/plans/`: one approved plan per build week (`week1-foundation.md`, `week2-fences.md`).
- `pyproject.toml`: the Python project (uv, Python 3.12): dev tools, pytest markers, ruff settings. `uv.lock` pins them.
- `docker-compose.yml`: the stack, project `arguswatch`: postgres, redis, cli-auth-init, worker. Secrets by name from `.env`.
- `docker/postgres/`: `init/` SQL run once on a new database (creates the `vector` extension).
- `docker/worker/`: the worker image (`Dockerfile`), its `entrypoint.sh` and `clean_settings.py` (clean CLI settings on every start), `managed-settings.json` (claude's root-owned policy: no claude.ai connectors, only the app's MCP server, fixed permission mode), and `env-mask` (the empty file over each repo's `.env`).
- `backend/app/agents/cards/`: role cards (orchestrator, coder, researcher, reviewer).
- `checks/locked/`: approved tests. Never write here. Week 1: `stack/`, `worker/`, `boot/`; `nightly/` for the night review; `hooks/` for the guard hook (worktree fence, locked-folder mkdir, editable commands).
- `checks/proposed/`: tests waiting for the user's approval, one folder per feature.
- `scripts/`: build helpers; `nightly_review.py` + `nightly_review.cmd` are the 02:00 read-only night review; `nightly_review_hidden.vbs` starts the .cmd with no console window.
- `.claude/`: Claude Code project settings, the path guard hook, the GitHub MCP header helper, and `commands/` (/start-session, /end-session). Claude Code may edit `commands/`; settings, hooks and helpers are fenced.
- `.vibe/`: Vibe project config (its fences; Vibe is read-only for now).
- `runs/` (local): one folder per task run, each with a `summary.md` (4 lines and a `## Usage` block, AGENTS.md rule 9); `runs/nightly/` holds the night reviews and `state.json` (last reviewed commit per branch).
