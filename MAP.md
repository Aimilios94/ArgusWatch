# MAP

One line per folder: what is there and where to look. Only paths that exist.
Entries marked (local) are git-ignored and skipped by the path check. From MVP item 17, CI fails if any other path here is missing.

- `AGENTS.md`: stack, rules, test command, pointers. Read first.
- `DECISIONS.md`: locked decisions and the log of changes.
- `docs/PLAN.md`: the full plan and the only master copy (since 4 Dec 2026); any rule change updates it in the same PR. Open only the section a pointer names.
- `docs/STATUS.md`: where the build stands, the next step, what waits for the user. Written by /end-session, read by /start-session.
- `docs/LESSONS.md`: one-line lessons from past sessions (date · what happened · what to do next time). Written by /end-session.
- `docs/prompts/codex/` contains the pilot's start-session and end-session instructions for the container chat.
- `docs/plans/`: one approved plan per build week (`week1-foundation.md`, `week2-fences.md`) and per side PR (`learning-harvest.md`, `budget-mode-cleanup.md`); also `capacity-routing.md` (capacity routing: spec and pilot notes) and `mode-switch-proposal.md` (mode switching with Dot, approved).
- `docs/learning/`: the learning harvest (findings, skill candidates, role notes, routing, process and HARNESS CHANGES, approvals, alarms, seeds, mcp, dot) and `expertise/` (`codex.md`, `reviewer.md`: first in every Codex and Vibe prompt). Written by /end-session, read by Dot's 5-day review.
- `docs/USAGE.md`: one row per run (models, usage, fix rounds, Vibe reviews, the user's minutes) and each session's starting token overhead.
- `pyproject.toml`: the Python project (uv, Python 3.12): runtime dependencies, dev tools, pytest markers, ruff settings. `uv.lock` pins them.
- `docker-compose.yml`: the stack, project `arguswatch`: postgres, redis, cli-auth-init, worker, codex. Secrets by name from `.env`.
- `docker/postgres/`: `init/` SQL run once on a new database (creates the `vector` extension).
- `docker/worker/`: the worker image (`Dockerfile`), its `entrypoint.sh` and `clean_settings.py` (clean CLI settings on every start), `managed-settings.json` (claude's root-owned policy: no claude.ai connectors, only the app's MCP server, fixed permission mode), and `env-mask` (the empty file over each repo's `.env`).
- `docker/codex/`: the Codex container (Task 0): `Dockerfile` (Codex pinned), `requirements.toml` (Codex's root-owned limits: sandbox modes, login store, MCP allowlist, no web search, unreadable `.env` and login), `config.toml` (copied over the user config on every start), `entrypoint.sh`, and `seccomp-codex.json` (Docker's default profile plus the user-namespace calls Codex's sandbox needs). It mounts only `C:\Worktrees\ArgusWatch-codex` and the `codex` folder of `cli-auth`.
- `backend/app/agents/cards/`: role cards (orchestrator, coder, researcher, reviewer).
- `backend/app/mcp/`: the stateless MCP server, per-run authorization, file tools, path fence and continuations (`results.py`), git tools on a per-call snapshot (`git_tools.py`), `fetch_url` (`fetch.py`), run tools and audit (`run_tools.py`), and the caps in `limits.py`. See `docs/mcp-tools.md`.
- `backend/app/hooks/`: the shared serialized MCP result limit in `result_limit.py`.
- `backend/app/api/`: FastAPI routes; `auth.py` is the login routes and the `argus_session` cookie.
- `backend/app/safety/auth/`: passkey login (MVP item 4): `service.py` (the rules), `store.py` (interface + in-memory store), `pg_store.py` (Postgres), `config.py`, and the PC commands `enrol.py` and `wipe.py` (`factory.py` builds the real service).
- `backend/app/runs/`: run folders (MVP item 5): `folders.py` (ids, layout, summary template, state.json, checkpoints) and `store.py` (the rows behind them and MCP run access; in memory until the `api` service).
- `backend/app/db/`: the database: `tables.py` (SQLAlchemy Core tables), `settings.py` (URL from the environment), `migrate.py` (`python -m backend.app.db.migrate`), `migrations/` (Alembic; new tables only by a new file in `versions/`).
- `checks/locked/`: approved tests. Never write here. Week 1: `stack/`, `worker/`, `boot/`; `nightly/` for the night review; `hooks/` for the guard hook (worktree fence, locked-folder mkdir, editable commands); week 2: `auth/` (login), `runs/` (run folders), `codex/` (the Codex container and its fence test); `hooks/` also holds the Vibe and Codex call rules and the Stop hook; learning harvest: `learning/` (the harvest files) and `scripts/` (gate, prompt builder, harvest check); `usage/` (the usage script); `orchestrator/` (the pilot's host scripts: session start, branch checks, publisher).
- `checks/proposed/`: tests waiting for the user's approval, one folder per feature.
- `scripts/session_host.py` starts, resumes and closes the interactive Codex pilot chat from the main checkout. Use `--print` for a process-free preview. Its `gate` and `review` actions call `scripts/session_checks.py` and write per-commit results under `runs/host/`.
- `scripts/tree_run.py` runs a command with a deadline and kills its whole process tree on expiry; the gate halves and the host checks use it. `scripts/worker_review.py` runs the diff review through the worker container (run it from the main checkout; on any failed review it prints Vibe's raw text).
- `scripts/publish_pr.py` lets the owner preview or publish the reviewed, full-gated commit from the trusted main checkout.
- `scripts/task_usage.py` reads Codex task token counts and limit windows from the current clone session. The pilot records the figures in `docs/learning/routing.md`.
- `scripts/`: build helpers; `nightly_review.py` + `nightly_review.cmd` are the 02:00 read-only night review; `nightly_review_hidden.vbs` starts the .cmd with no console window; `linux_tests.sh` runs pytest on the Codex clone (or a worktree) in a throwaway container with no network, no cli-auth and no `.env` (the Linux half of the check gate); `gate.py` + `gate.sh` + `gate.ps1` are the whole check gate in one command (result in `runs/gate/last.json`); `build_prompt.py` puts the expertise guides first in Codex and Vibe prompts and anonymises reviewer prompts; `harvest_check.py` is the zero-token alarm check of /end-session (alarms into `docs/learning/alarms.md`); `usage.py` writes Claude and Codex limit usage to `runs/usage/latest.json` (local; PLAN point 42). The nightly kills its test run's whole process tree on a timeout (2-hour cap in the `.cmd`); the gate also checks text writes without `newline=` (locked-file hits go to `runs/gate/warnings.txt`).
- `.claude/`: Claude Code project settings, the path guard hook, the Stop hook (`stop_gate.py`: no "finished" claim without a passing gate), the GitHub MCP header helper, and `commands/` (/start-session, /end-session). Claude Code may edit `commands/`; settings, hooks and helpers are fenced.
- `.vibe/`: Vibe project config (its fences; Vibe is read-only for now).
- `runs/` (local): one folder per task run, each with a `summary.md` (4 lines and a `## Usage` block, AGENTS.md rule 9); `runs/nightly/` holds the night reviews, `parts.json` (diff parts already reviewed), `tests_timeout.log` and `state.json` (last reviewed commit per branch).
- `C:\Vault\ArgusWatch` (local): outside the repo, the user's read-only Obsidian copy; `C:\Vault\tools\vault_sync.py` updates it (PLAN point 46).
