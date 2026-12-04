# Week 1 plan: Foundation (MVP items 1–3)

Approved 2 Dec 2026, with the answers below. Branch `feat/week1-foundation`, one PR.
Done when (docs/PLAN.md): Docker Compose and the worker container start every service after a
reboot; the CLIs log in once and keep their logins in `cli-auth`.

## Order of work
1. **Tests first.** The proposed tests are in `checks/proposed/{stack,worker,boot}/`. They move to `checks/locked/` with `git mv` after the user's OK. No code before that.
2. **Python project.** Root `pyproject.toml` (uv, Python 3.12) and `.python-version`.
   - Dev dependencies: pytest, ruff, pyyaml.
   - pytest: `testpaths = ["checks/locked", "backend/tests"]`, `addopts = "--strict-markers --import-mode=importlib -m 'not integration and not host and not reboot and not login'"`.
   - Markers:
     - `integration`: needs the running stack
     - `host`: Windows settings
     - `reboot`: run after a reboot
     - `login`: run after the one-time CLI logins
   - Plain `uv run pytest` (and so the nightly review and CI) needs no Docker.
3. **Item 1: stack.** `docker-compose.yml`, project `arguswatch`:
   - `postgres`: `pgvector/pgvector:<exact pg17 tag>`.
     - Data on the `pgdata` volume; `docker/postgres/init/01-vector.sql` creates the extension.
     - Health check: `pg_isready`.
   - `redis`: `redis:<exact 8.x tag>` with `--appendonly yes --requirepass "$REDIS_PASSWORD"`.
     - Data on the `redisdata` volume; health check: an authenticated `ping`.
   - Every service:
     - `restart: unless-stopped`, so the kill switch's stop sticks
     - a health check
     - no host ports
     - secrets only as `${NAME:?}`, never `env_file`
   - Also: the `researcher.md` role card, and updates to MAP.md, AGENTS.md and DECISIONS.md.
4. **Item 2: worker.**
   - Files: `docker/worker/Dockerfile`, `entrypoint.sh` and `env-mask` (an empty file).
   - Base image: Debian slim with Node, uv and Python 3.12.
   - CLIs: `claude`, `vibe`, `agy`, installed the documented way.
   - Runs as the non-root user `agent`.
   - Mounts:
     - `..` (C:\Projects) at `/projects`, read-write
     - `env-mask` over the `.env` of every repo under C:\Projects, read-only, one line per repo
     - `./checks/locked` over `/projects/ArgusWatch/checks/locked`, read-only
   - Home: `/home/agent` is a tmpfs, empty on every start. Only the CLI login folders persist, as sub-paths of the `cli-auth` volume: `~/.claude` (with `CLAUDE_CONFIG_DIR` pointing there, so claude's state file stays inside it) and `~/.vibe`. agy's folder is added once it is known.
   - Limits: 6 CPUs, 8 GiB.
   - Never mounted: the Docker socket, the Windows home folder, personal CLI settings.
   - The entrypoint rewrites clean CLI settings on each start:
     - claude: no MCP servers, telemetry off
     - vibe: no MCP servers, `enable_connectors = false`
     - agy: telemetry off
     
     Then it runs `sleep infinity` until week 3 adds the queue worker.
   - The user's one-time logins: `docker compose exec -it worker claude` (then `/login`), `vibe --setup`, and agy's login.
5. **Item 3: boot.** Already in place, and all 6 host checks passed on 2 Dec:
   - Tailscale is an automatic service and runs unattended.
   - Sleep and hibernate on AC are set to never.
   - Auto-login is off.
   - Docker Desktop's own "Start when you sign in" is on.
   
   Compose restarts the services itself (`unless-stopped`).
6. **Review and Done when.**
   - Vibe reviews the diff (findings go in the PR).
   - `uv run pytest`, `-m integration` and `-m host` all pass.
   - After the logins: `uv run pytest -m login`.
   - After the user reboots and signs in: `uv run pytest -m reboot`, and each CLI answers a one-line prompt without logging in again.
   - The MAP.md entries land in the same commit as the files they name.

## Proposed tests (76)
| Folder | File | Runs | Checks |
| --- | --- | --- | --- |
| stack | test_compose_static.py | always | project name, services, `unless-stopped`, health checks, pinned images, pgvector pg17 + init SQL, Redis AOF + password, named volumes, no ports, no `env_file`, secrets only as `${NAME:?}`, `GITHUB_MCP_TOKEN` nowhere in compose, every compose variable in `.env.example`, `.env.example` has no values, `.env` in `.gitignore` |
| stack | test_repo_context.py | always | role cards for orchestrator, coder, researcher, reviewer; every MAP.md path exists; MAP lists the week 1 paths |
| stack | test_stack_live.py | integration | restart policy, no host ports, `vector` installed, Postgres and Redis data survive a restart, Redis refuses clients without the password, AOF on |
| worker | test_worker_static.py | always | built from `docker/worker`; `/projects` read-write; `.env` masked by an empty read-only file; `checks/locked` read-only; home is a tmpfs; `~/.claude` and `~/.vibe` on `cli-auth`; `cli-auth` only at `~/.<name>` folders, and nothing else persistent under home; host paths only inside C:\Projects, no Docker socket; 6 CPUs and 8 GiB; no extra privileges or ports; non-root; no `env_file` |
| worker | test_worker_live.py | integration | non-root; repo writable; every repo's `.env` under C:\Projects empty and read-only; locked checks read-only; no Docker socket or `/mnt/c`; limits as Docker reports them; home is a tmpfs and the login folders are on `cli-auth`; login folders survive a recreate; the rest of home is wiped by a restart; the 3 CLIs installed; only the app's MCP server (`arguswatch`) in the claude and vibe settings; Mistral connectors off; no `gh` login |
| worker | test_worker_login.py | login | claude stays logged in across a recreate (only the true/false status is read) |
| boot | test_boot_host.py | host | Tailscale automatic, running and unattended; no sleep or hibernate on AC; no auto-login; Docker Desktop starts at sign-in |
| boot | test_after_reboot.py | reboot | waits up to 5 minutes, then every service must be healthy and have started after the last Windows boot |

How they were checked:
- The 40 tests that need no Docker pass against a sample correct compose file.
- Each of 26 broken variants fails at least one test.
- The 6 host checks pass on this PC.
- Vibe reviewed the drafts; 11 of its 15 findings were applied fully or in part.

Known limits:
- Without Docker, the static tests can't prove that `..` is C:\Projects; the live tests do.
- A new repo under C:\Projects needs its own `.env` mask line, and the live test fails until it has one.
- vibe and agy logins are checked by hand until their login files are known; they then get their own proposed tests.

## Answers (2 Dec 2026)
1. Docker Desktop starts by its own "Start when you sign in" setting, not a Task Scheduler task (recorded in DECISIONS.md).
2. Tailscale "Run unattended" is on.
3. Postgres 17 + pgvector and Redis 8, with exact versions pinned.
4. Every repo's `.env` is hidden in the worker.
5. Only the CLI login folders persist on `cli-auth`; the rest of home is fresh on each start.
6. The Researcher card is added in week 1.
7. agy's settings and login tests come once its files are known.
8. In week 1 the worker only writes its settings and stays up; Postgres and Redis publish no host ports.

## Not in week 1
FastAPI app, n8n, the MCP server, the arq worker and the heartbeat (items 4–15).
