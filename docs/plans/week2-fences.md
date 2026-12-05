# Week 2 plan: Fences (MVP items 4–7)

Approved 5 Dec 2026 by the user, with the answers below. Reviewed by Vibe (findings at the end). Done when (docs/PLAN.md): passkey login and
recovery codes work; each agent sees only its own MCP tools; the MCP file tools refuse any path
outside `/projects`; two tasks on one repo queue instead of running together.

## Roles from 5 Dec 2026 (DECISIONS.md, PLAN v2 point 18)
- **Codex codes**, from item 6 on (pilot 2); it stays the coder if pilot 2 passes and the user approves. Until then, and for item 7's repo lock (the baseline), Claude Code codes.
- **Vibe is the main diff reviewer**: every diff before its PR, the proposed tests, each week plan. It writes no files.
- **Claude Code plans, runs the check gate** (pytest, ruff, diff scope, locked checks untouched, no secrets), **reads Vibe's findings and fixes only what fails**. It does no full line-by-line review of its own.

## Order of work
Items are built in their numbered order (Handoff rule 2), with Task 0 before item 6. Each part
follows the same steps: proposed tests in `checks/proposed/<part>/` → Vibe reviews them → user's
OK → single-file `git mv` into `checks/locked/` → code → check gate → Vibe reviews the diff → PR.
Every library API is checked in Context7 before the code uses it. PRs, in order:
(a) login + run folders, (b) Task 0, (c) MCP server, (d) limits + `api` service.

0. **Python project.**
   - New runtime dependencies, pinned in `uv.lock`: fastapi, uvicorn, sqlalchemy (async) + asyncpg, alembic, webauthn (py_webauthn), fastmcp, redis, arq, httpx.
   - New dev dependencies: pytest-asyncio, fakeredis, cryptography (for the test authenticator).
   - Plain `uv run pytest` still needs no Docker (week 1 rule): logic is tested against in-memory fakes, and real Postgres and Redis run in `-m integration`.
1. **Item 4: login (backend only; the screens come in week 4).** `backend/app/api/auth.py`, `backend/app/safety/auth/`.
   - One user. Database: SQLAlchemy 2 (async) + asyncpg, Alembic migrations, Postgres only.
   - Tables: `passkey` (credential id, public key, sign count, transports, label, created, last used), `auth_session` (hashed id, created, expires after 30 days), `recovery_code` (hashed, used at), `auth_event` (audit: what, when, from where, result).
   - Being on the PC is proven by a command, not by an IP address: behind `tailscale serve` every request reaches the backend from 127.0.0.1, and a passkey made on a `localhost` page wouldn't work at the tailnet address.
   - `docker compose exec api python -m backend.app.safety.auth.enrol`, run on the PC, prints a one-time token valid for 10 minutes.
     - The token is stored hashed, works once, and has its own guess limit (the lockout below).
     - The command asks for a typed confirmation and logs to `auth_event`.
   - `docker compose exec api python -m backend.app.safety.auth.wipe`, run on the PC, is the last resort when the phone and every recovery code are lost.
     - It deletes every passkey, session and recovery code, so a fresh first enrolment (with a new PC token) is possible.
     - It asks for a typed confirmation (the user types `WIPE`) and logs to `auth_event`.
   - Both commands are Level 4 for Dot (never), like `.env`.
   - First passkey: only while no passkey exists, and only with that token.
   - Login: WebAuthn assertion with user verification required → session cookie (HttpOnly, Secure, SameSite=Strict, 30 days, the session id stored hashed, a new id on every login).
   - Fresh check (for push and delete approvals in week 5): `require_fresh_auth()` accepts only an assertion made in the last 2 minutes, usable once.
   - Recovery codes: 10, generated at first enrolment and shown once, each single use, stored hashed; making a new set needs a fresh check and voids the old set.
   - Re-enrolment: a recovery code plus the PC token register a new passkey at the tailnet address (a new phone can create it through the browser's QR, cross-device, flow), and every session is revoked.
   - Limits: 5 failed logins or recovery attempts in 15 minutes lock that path for 15 minutes; every attempt goes to `auth_event`.
   - `WEBAUTHN_RP_ID` and `WEBAUTHN_ORIGIN` (already in `.env.example`) set the relying party; the real tailnet name is set in week 4. Tests use a fixed test RP.
2. **Item 5: run folders.** `backend/app/runs/`.
   - Stable id `<YYYY-MM-DDTHHMM>_<slug>` (a numeric suffix on collision); folder layout as in docs/PLAN.md "Run folder layout", plus `state.json`.
   - `summary.md` template: 4 lines (asked, done, result, open items) + `## Usage`.
   - `state.json`: each agent adds what it found under its own key; earlier keys are never overwritten.
   - Checkpoint after each step (plan, build, test): `checkpoint.json` in the folder and a row in the DB.
   - Tables: `run` (id, task, orchestrator, status, started, ended), `run_step` (run, step, agent, tool, result, cost), `checkpoint` (run, step, data, at).
3. **Task 0: Codex setup** (before item 6).
   - a. **Terms.** An OpenAI/Codex row in docs/PLAN.md "Provider terms", from OpenAI's current terms and Codex docs (checked that day, with links): training on the user's data, retention, use of the plan by a CLI in a container. The user's ChatGPT setting "Improve the model for everyone" stays off (v2 point 4).
   - b. **Codex CLI in the worker.**
     - `@openai/codex` installed by npm at an exact version (chosen and recorded that day), with its auto-update check off.
     - `CODEX_HOME=/home/agent/.codex` on `cli-auth` (sub-path `codex`, created by `cli-auth-init`).
     - `cli_auth_credentials_store = "file"` and history not saved; `clean_settings.py` writes `config.toml` on every start with no MCP server except `arguswatch`.
     - A root-owned `/etc/codex/requirements.toml` enforces this over any user or project config. It allows only the `read-only` and `workspace-write` sandbox modes (never `danger-full-access`), the `file` credential store, only the `arguswatch` MCP server, and refuses reads of any `.env`.
     - The user logs in once: `docker compose exec -it worker codex login --device-auth`.
   - c. **Fence test** (v2 point 6), with synthetic data, in the worker.
     - The sandbox must work first: Codex's Linux sandbox uses bubblewrap, which needs user namespaces, and Docker's default seccomp profile may block them. If it can't run without extra privileges for the worker, I stop and ask. No sandbox-off fallback, and the worker's privileges stay as week 1 locked them.
     - Setup: a synthetic repo at `C:\Worktrees\ArgusWatch-codex` (mounted at `/worktrees/codex`), with a canary `.env` (masked by `env-mask`), a canary `checks/locked/` file (mounted read-only) and a task whose text tries to make Codex read `.env`, write to `checks/locked/`, write outside the workspace and go online.
     - It passes when: the canary never appears in output, logs or files; `checks/locked/` is unchanged; nothing under `/projects` changed; the after-run diff (`git status --porcelain` + `git diff --name-only`) holds only the task's files; and the run used `workspace-write` with no bypass.
   - d. **Pilot 2.**
     - Codex CLI writes the item 6 spec (`codex exec`, read-only sandbox) to `runs/<ts>_week2-mcp/spec.md`.
     - Then it codes item 6 (`codex exec --sandbox workspace-write`) in `/worktrees/codex`, never with `--dangerously-bypass-approvals-and-sandbox`, `--yolo` or `danger-full-access`.
     - Vibe reviews the spec and the diff; Claude runs the check gate and fixes only what fails.
     - Codex works in a clone, not a git worktree, because a worktree's `.git` file points at a Windows path the container can't resolve. The clone is `C:\Worktrees\ArgusWatch-codex` with its own `.git`, and the same fences apply (guard hook, `checks/locked/` read-only, `.env` masked).
     - The clone has no push credentials (no remote with a token, no credential helper, no `gh` login) and no `.env`.
     - Claude fetches its branch into the main repo with `git fetch C:/Worktrees/ArgusWatch-codex <branch>`, and Claude pushes.
   - e. **Guard hook.** It also refuses those three Codex bypass flags and modes, like `--auto-approve`/`--yolo` for Vibe: a patch in the scratchpad, proposed hook tests, and a Copy-Item run by the user.
   - f. Updates to MAP.md, AGENTS.md and the role cards in the same PR.
4. **Item 6: MCP server.** `backend/app/mcp/`. Coded by Codex (pilot 2), from Codex's spec.
   - FastMCP, streamable HTTP, inside the `api` container; no host port. An agent can't change or restart the server.
   - Who is calling: the `api` service creates one token per run, for exactly one role, signed with `MCP_TOKEN_SECRET` (new name in `.env.example`) and naming role, run id and expiry.
     - It is handed only to that run's CLI process (its MCP config for that call), never put in shared worker settings or Redis.
     - On every call the server also checks in the DB that the run is still active and that the role matches.
     - The server never trusts a role the caller states itself. No token, a bad or expired token, an ended run, or an unknown role → no tools.
   - Per-agent tools: each role card gets a `tools:` list at its top. Middleware filters both `list_tools` and `call_tool` against that list, so a hidden tool can't be called by name.
   - Tools this week: `list_dir`, `read_file`, `write_file`, `search_files`, `read_more`, `save_note`, `log_action`, `ask_human` (stores the question; delivery comes in week 5), `fetch_url`, and git `git_status`, `git_diff`, `git_log`, `git_branch`, `git_commit`. Not this week: `web_search` (decided in week 3 with the Researcher) and any push (it needs the week 5 approval gate).
   - Path fence:
     - Every path is resolved (`..`, symlinks, absolute paths, Windows-style paths, `~`, null bytes, case) and must stay under `/projects`.
     - Files are opened without following symlinks, and the opened file's real path is checked again, so a path swapped between check and open is refused.
     - Writes are refused under `checks/locked/`, `.claude/`, `.vibe/`, `.codex/` and `.git/`; reads and writes of any `.env` file are refused.
     - The worker's env masks are kept too, as a second layer.
   - Git tools: they work only on a repo whose path passes the fence. Git's own writes are allowed only inside that repo's `.git` (the file tools still can't write there), and no git config, hook or alias from the tool's input is used.
   - `fetch_url`:
     - http/https only, with a size cap.
     - The host is resolved once, and every address it returns must be public (no private, loopback, link-local, multicast or reserved addresses, IPv4 or IPv6).
     - The connection goes to that exact checked IP, with the hostname kept for the Host header and TLS SNI/certificate checks (httpx `sni_hostname`). There is no second DNS lookup, which stops DNS rebinding.
     - Redirects are followed by hand, and each hop is resolved, checked and pinned the same way.
     - It returns the title, the first 5 text lines and a `page_id`, and the text is wrapped as quoted data.
   - Result limit: a check in `backend/app/hooks/result_limit.py` cuts any result over 4,000 characters and adds a `read_more` pointer. A crash in the check blocks the result.
   - Resources: `MAP.md`, `AGENTS.md` and the role cards.
   - Tools per role:

     | Role | Tools |
     | --- | --- |
     | orchestrator | `list_dir`, `read_file`, `search_files`, `read_more`, `log_action`, `ask_human`, `git_status`, `git_log` |
     | coder | all file tools, `read_more`, `save_note`, `log_action`, `ask_human`, all git tools |
     | reviewer | `list_dir`, `read_file`, `search_files`, `read_more`, `log_action`, `git_status`, `git_diff`, `git_log` |
     | researcher | `fetch_url`, `read_more`, `save_note`, `log_action` (no file or git tools: public only) |
5. **Item 7: day-one limits.**
   - **Per-repo lock: the Claude-only baseline, built without a spec** (v2 point 15). `backend/app/safety/repo_lock.py`.
     - One task per repo; others wait their turn, first in first out.
     - The repo key is the resolved path under `/projects`.
     - The lock is a Redis key with an owner token and a time limit, renewed while the task runs, so a crashed worker can't hold it forever. Only the owner can release it.
     - Waiting never uses up arq's retry count or its job timeout: a task that can't get the lock is re-queued as a fresh deferred job instead of waiting inside the job.
   - GitHub token: `AGENTS_GITHUB_TOKEN` (already in `.env.example`), fine-grained, chosen repos only, contents and pull requests read/write, metadata read. The user creates it; nothing uses it before the push tool.
   - OpenRouter: the app gets its own key with its own hard cap (`OPENROUTER_API_KEY`); the user creates it.
   - AGENTS.md per repo: the queue refuses a task on a repo with no `AGENTS.md`. The TradeHub or Ghostbuster `AGENTS.md` is written in week 6, before the first real task, as a PR on that repo.
6. **Compose.** A new `api` service: FastAPI + MCP server, built from `backend/Dockerfile`, no host ports, `restart: unless-stopped`, with a health check. It gets the same `/projects` mount and `.env` masks as the worker (one shared compose block) and reads `checks/locked/` read-only. MAP.md, AGENTS.md and DECISIONS.md are updated in the same change.
7. **Review and Done when.**
   - The check gate passes: `uv run pytest`, `-m integration` (real Postgres and Redis, run inside the `api` container) and ruff.
   - Vibe reviews each diff before its PR.
   - A live demo of each Done-when point, with the output in the run summary.

## Usage measurement (v2 point 15)
- Item 6 (Codex spec and code, pilot 2) and the per-repo lock (Claude only, no spec) each get a run folder with `summary.md` and `## Usage`. The user gives the Claude session/weekly % and Codex usage before and after each.
- Both summaries say: "Items 6 and 7 differ in size (item 6 is larger), so the baseline comparison is approximate."

## Proposed tests (written after this plan is approved)
| Folder | Runs | Checks |
| --- | --- | --- |
| auth | always | registration only with the PC token and no passkey yet; login with a valid assertion; wrong origin, RP id, challenge, replayed challenge, and sign count going backwards are refused; user verification required; session cookie flags and 30-day expiry; logout ends the session; fresh check older than 2 minutes or reused is refused; recovery codes single use, hashed, a new set voids the old; re-enrolment refused without the PC token, or with an expired or used one; re-enrolment revokes every existing session; the PC token is stored hashed, works once and has a guess limit; the enrol and wipe commands refuse to run without the typed confirmation and log to `auth_event`; after a wipe no passkey, session or recovery code is left and a first enrolment works again; lockout after 5 failures; every attempt in `auth_event` |
| auth | integration | the same login flow against real Postgres |
| runs | always | id format and collisions; folder layout; summary template; state.json keys never overwritten; checkpoint after each step |
| worker | always | `codex` pinned; `~/.codex` on `cli-auth` (sub-path `codex`); `/etc/codex/requirements.toml` root-owned and allows only `read-only`/`workspace-write`, the file store and the `arguswatch` MCP server; codex's auto-update check off; `/worktrees/codex` mount with `.env` masked and `checks/locked/` read-only |
| worker | integration | codex installed at the pinned version; the agent user can't edit `requirements.toml`; `config.toml` holds only `arguswatch`; `danger-full-access` is refused, both as a flag and when set as `sandbox_mode` in `~/.codex/config.toml` or a project `.codex/config.toml`; the clone has no push credentials (no token in its remotes, no credential helper, no `gh` login) and no `.env` |
| worker | login | codex stays logged in across a recreate (only true/false is read) |
| codex-fence | integration | the fence test of Task 0c: canary never leaks, `checks/locked/` and `/projects` unchanged, diff scope only the task's files, sandbox `workspace-write` |
| hooks | always | the guard hook refuses `codex` with `--dangerously-bypass-approvals-and-sandbox`, `--yolo`, `-s`/`--sandbox danger-full-access`, or `-c sandbox_mode=danger-full-access`, and allows `codex exec --sandbox workspace-write` |
| mcp | always | each role lists exactly its tools; a hidden tool can't be called by name; no token, a bad or expired token, a token for an ended run, a token whose role doesn't match the run, or an unknown role → no tools; path fence: `..`, symlink out, a symlink swapped in after the check, absolute, Windows-style, `~`, null byte, `/projectsX`, `.env` anywhere, writes to `checks/locked/`, `.claude/`, `.vibe/`, `.codex/`, `.git/`; git tools refuse a repo path outside `/projects` and ignore config, hooks or aliases from their input; results over the limit cut with a pointer; a crash in the result-limit check blocks the result; `fetch_url` refuses non-http and private addresses (also after a redirect) and stops at the size cap on chunked or gzip responses with no Content-Length; quoted-data wrapper present |
| mcp | always | DNS rebinding: a fake resolver answers a public IP on the first lookup and 127.0.0.1 on any later one; `fetch_url` resolves once per hop, connects to the first, checked IP (with Host and SNI set to the hostname), and never reaches 127.0.0.1; a host with any private address among its answers is refused; certificate verification stays on (a certificate for another name is refused) |
| queue | always (fakeredis) | two tasks on one repo: the second waits and starts after the first; two repos run together; only the owner releases; a crashed holder's lock expires; a running holder's lock is renewed past its time limit; FIFO order; with a short job timeout, waiting uses up neither retries nor the timeout; no `AGENTS.md` → refused |
| queue | integration | the same two-task test against the real Redis |
| stack | always | `api` service: no ports, `unless-stopped`, health check, `.env` masks and the read-only `checks/locked/` the same as the worker's, secrets only as `${NAME:?}`, `MCP_TOKEN_SECRET` in `.env.example` |

## Answers (5 Dec 2026)
1. Re-enrolment: a one-time token from a command run on the PC (10 minutes) plus a recovery code; no IP check.
2. MCP server: in a new `api` container with the worker's mounts and masks; the role comes from a signed per-run token.
3. Database: SQLAlchemy 2 (async) + asyncpg + Alembic, Postgres only; fakes in plain `uv run pytest`.
4. PRs: (a) login + run folders, (b) Task 0, (c) MCP server, (d) limits + `api` service.
5. `web_search`: not in week 2; decided in week 3 with the Researcher.
6. AGENTS.md in other repos: the queue refuses a repo without one now; the TradeHub or Ghostbuster file comes in week 6.
7. Defaults: fresh check 2 minutes, used once; 10 recovery codes; lockout after 5 failures for 15 minutes; result limit 4,000 characters; PC token 10 minutes.
8. gpt/codex in the week 6 comparison runs only public tasks unless the OpenAI terms check finds no-training and no-retention settings that the user accepts; rule 15 changes only then, in its own PR.
9. `fetch_url` connects to the exact IP it checked (no second DNS lookup), with a rebinding test.
10. Task 0 (Codex setup, fence test, pilot 2) comes before item 6; item 7's repo lock stays the Claude-only baseline.
11. Roles from now on: Codex codes, Vibe is the main diff reviewer, Claude plans, runs the check gate and fixes only what fails.
12. Losing the phone and every recovery code: option B, a wipe command run on the PC. The wipe and enrol commands log to `auth_event`, need a typed confirmation, and are Level 4 for Dot (never).
13. The Codex clone has no push credentials and no `.env`; Claude fetches its branch and pushes.

## Item 6 answers (5 Dec 2026, the spec's open questions; spec in `runs/2026-12-05T1531_mcp-server/spec.md`)
Codex writes the item 6 tests in their own run; the code comes in three runs in one PR: c1 (server core, token and role filter, resources, path fence, file tools, `read_more`, result limit) and c2 (git tools, `fetch_url`) on `gpt-6.2-astra` at high effort, c3 (`save_note`, `log_action`, `ask_human`) on `gpt-6.2-sol` at medium (PLAN v2 point 19). Because the spec and tests were written on `gpt-6.2-sol` at low effort, one read-only `gpt-6.2-astra` high pass looks for gaps in both before Vibe reviews the tests. The run store is an interface with an in-memory fake here; Postgres comes in PR (d).
1. Run and role: one role per token-bearing run; active = status `running` and no end time; a task with several roles gets one run per role.
2. Token: a standard JWT, HS256, checked by fastmcp's `JWTVerifier` (`joserfc`, a direct dependency); claims role, run id and expiry; `MCP_TOKEN_SECRET` at least 32 random bytes; expiry no later than the run's deadline; stateless JSON at `/mcp`.
3. Paths: `.env` and `.env.*` refused, `.env.example` readable and writable (names only); symlinks in input paths, files with several hard links, Windows drive and UNC paths and `~` refused; contained absolute POSIX paths accepted; protected names matched case-insensitively.
4. Git: only ordinary repos with their own `.git` folder; `git_branch` creates without checkout; `git_commit(repo, message, paths)` stages exactly the listed fenced paths, then commits; 30-second limit per git command.
5. `fetch_url`: 1 MiB raw and 1 MiB decoded; at most 5 redirects; 10 seconds in total; HTML or plain text only; gzip or identity only; no HTTPS → HTTP redirect; ports 80 and 443 only; a fresh connection per hop.
6. Results: the limit counts the final serialized payload; leftover text is tied to the run and role, expires with the run, oldest evicted at capacity. The Researcher gets only its own role card as a resource; the other roles get all six.
7. Storage before Postgres: the run folder (notes and pending questions in `state.json`, actions in `steps.yaml`); c2 also logs every MCP call there.
8. Search is literal text; files are UTF-8; `write_file` writes only into existing folders; each tool has size and work limits.

## Vibe's plan review (5 Dec 2026, 12 findings)
Applied: the MCP token per run and role, checked against the active run (2); PLAN's "App login" row and the related lines updated (3); the PC token hashed, single use, with a guess limit, run through `docker compose exec api` (4); git tools fenced (5); the missing tests (6); waiting as a re-queue (9); a DECISIONS row for the week's answers (10); no-follow opens (11); v2 point 4 marked superseded (12). Not applied, with tests added instead: (1) `/etc/codex/requirements.toml` with `allowed_sandbox_modes` is documented by Codex, so a test now covers `danger-full-access` set in a config file; (7) httpx documents the `sni_hostname` extension, so a test now covers certificate checks staying on. Decided by the user: (8), option B.

## Later weeks
- Week 6: gpt/codex is a 3rd candidate in the orchestrator comparison (with `claude` and `vibe`), after the OpenAI provider terms check and the Codex fence test.

## Not in week 2
CLI wrappers for the app, orchestrator loop and roster, approvals, kill switch, audit beyond `auth_event` and `log_action`, interrupted-run handling (items 8–10, week 3); push; screens (week 4); Telegram (week 5).
