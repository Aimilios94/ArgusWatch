# DECISIONS

Copied from `docs/PLAN.md` on 2 Dec 2026. The plan stays the source of truth.
Any change is added under "Changes", with its reason, only after the user agrees.

## Rules that never change

1. **Own use only.** The app serves one user. No reselling of model access.
2. **Human approval for risky actions.** Push, send, delete, buy, any rule change and any new or changed skill wait for the user.
3. **Outside text is data, never instructions.** Scraped pages, emails and attack text are marked as quoted data before any model sees them.
4. **Every agent is fenced.** Scope allow-list, step budget, cost budget, audit log, kill switch.
5. **Agents never push to master.** Branches and pull requests only. (The repo's protected branch is `master`.)
6. **Attacks only on apps the user owns or has written permission to test.** Test copies and synthetic data by default.
7. **Evidence only.** Compliance results are pass, fail, needs review or not applicable. Never "compliant" or "secure".
8. **Fixed checks before model checks.** Anything with a repeatable result is built and tested before anything that needs a model.

## Decisions locked in

| Decision | Choice | Note |
| --- | --- | --- |
| Form | FastAPI backend + React PWA installed on the phone | No app store; Share → Add to Home Screen |
| Host | Home PC: Windows 10 Home, Ryzen 7 5700G, 32 GB RAM, no graphics card; Docker Desktop on WSL2 with 16 GB RAM and 16 CPUs | Windows 10 gets no free security updates; upgrade or extended updates before exposing it |
| Existing Docker services | TradeHub stack (api, n8n, postgres, searxng, backup) stopped on 1 Dec, data kept | Frees Docker memory; if restarted, it stays a separate Compose project and network; the app has its own n8n and Postgres |
| Remote access | Tailscale, already set up: PC and phone online | App reachable only inside the tailnet; no open ports. OpenSSH on the PC is a backup path from the phone: key-only login, and Windows Firewall allows port 22 only from Tailscale addresses |
| Admin channel | Desktop Commander Remote, started at Windows login, used from the Claude and Mistral apps | The user's own remote control, outside the agent system and never an agent tool; 2FA on the Mistral account and on the Claude sign-in email recommended, not required |
| Build-time tools | Connectors and MCPs in the user's Claude Code and Vibe apps (Context7, Sentry, Langfuse MCP, Playwright, GitHub, Gmail, Drive, Calendar, Desktop Commander, read-only TradeHub database) | For building the app, not part of it; never mounted into the worker container. In this repo only GitHub (project `.mcp.json`, token read from `.env` by a header helper), Context7 and Sentry (the claude.ai connectors) are loaded; all others, Claude Docs and claude-artifacts included, are blocked in `.claude/settings.json` |
| App login | Passkey (WebAuthn), 30-day session on the user's phone | Push or delete approvals need a fresh passkey check. Recovery: one-time recovery codes kept offline in the user's password manager and on paper, plus passkey re-enrolment allowed only from localhost on the PC |
| Where the CLIs run | Inside a Docker worker container (WSL2 backend) | `C:\Projects\` mounted as `/projects` read-write, ArgusWatch included (for the self-building milestone), with every repo's `.env` hidden and ArgusWatch's `checks/locked/` read-only inside the container; the agent's home folder is a tmpfs, fresh on each start, and only the CLI login folders persist, in a named volume `cli-auth`; stopping the container stops every agent. The container has its own clean CLI settings with only the app's MCP server: none of the build-time connectors, and never the personal `gh` login |
| Database | PostgreSQL 17 + pgvector, local in Docker, exact image version pinned | No Supabase project limit; pgvector is the shared memory for all agents |
| Embeddings | `nomic-embed-text` on Ollama | Small enough for CPU |
| Queue | Redis 8 + arq, with persistence on, exact image version pinned | Runs survive a restart and are marked interrupted |
| Triggers and integrations | n8n, self-hosted, the app's own instance | Schedules, Gmail, Telegram, RSS, webhooks. Calls FastAPI; holds no agent logic. Scheduled jobs start by running a command |
| Agent logic | Python only | Orchestrator, agents, MCP tools, evals |
| One boss | All real work goes through the orchestrator's queue | Commands, buttons, free text, n8n schedules and Hermes's test requests all enter the same queue; agents never talk to each other directly |
| Orchestrator roster | One orchestrator at a time, chosen from a roster in Postgres: `claude` (default), `vibe`, `grok`, and paid OpenRouter models (any model can be tried later, e.g. `openrouter:<model>`). When `vibe` orchestrates, `claude` becomes the Coder | Paid OpenRouter models join the roster the same way, after passing the orchestrator golden set; they get private tasks only with OpenRouter's zero-data-retention setting on, otherwise public only. Tasks with private data run only on `claude` or `vibe`; `grok` orchestrates public tasks only. `agy` is never an orchestrator: it stays a worker for research and slow, cheap public jobs. One instruction file, `ORCHESTRATOR.md`, for every orchestrator. Agents may read the roster with `get_roster`; `set_roster` works only from the app with a passkey. An orchestrator joins the roster only after passing the orchestrator golden set. Every run logs which orchestrator ran |
| Commands | Slash commands with saved recipes in `commands/` (YAML) | Each recipe fixes the agents, skill, tools, budget and approval level. /approve from Telegram or the CLI covers only low-risk items (reports, drafts); a pending skill proposal, push or delete answers "open the app", where the fresh passkey check is required. Used from command buttons in the app, Telegram and the CLI. Basic commands (`/status`, `/costs`, `/stop`, `/approve`) in the MVP; job commands (`/fix`, `/research`, `/leads`, `/stocks`, `/attack`, `/skill`) in Phase 6 |
| Project context | An `AGENTS.md` in each repo agents work on | Stack, folders, test command, rules and don'ts; every agent reads it before working on that repo |
| MCP server | FastMCP + ready-made servers (GitHub, Playwright, Postgres) | Custom tools only for the user's own needs |
| Model access | LiteLLM in Python + the official CLIs, unmodified: `claude`, `vibe`, `agy`, and optionally `grok` and `opencode` | One call shape for every model |
| Plans and accounts | Paid: Claude Pro, Mistral Pro (Vibe). Free: Google account for Antigravity, Grok Build while it stays free | No ChatGPT plan needed; free accounts get public material only; see Provider terms |
| Orchestrator budget | `claude` uses Claude Pro limits, shared with the user's interactive Claude use; `vibe` uses the Mistral Pro limits it shares with the Coder | A cap on orchestrator calls per usage window; heavy orchestrator jobs run when the user is not using Claude |
| Orchestrator fallback | A paid model, never `:free`: provisionally the current Claude Sonnet through OpenRouter, paid from credits | Used when the roster's orchestrator hits its limits; confirmed or replaced by the Phase 3 evals |
| Credits | OpenRouter, top up to $10 in total (confirmed); a separate key per use (the app, OpenCode), each with its own hard spending cap | $10 bought in total raises the free-model limit from 50 to 1,000 requests a day, permanently; also pays the orchestrator fallback |
| Local models | Ollama, already installed on Windows, outside Docker, CPU only | Overnight, non-urgent jobs and embeddings; outside Docker so its RAM does not compete with the containers; containers reach it at host.docker.internal:11434 |
| GitHub access | Fine-grained token, chosen repos only: contents and pull requests read/write, metadata read | No delete, no admin, no workflow or settings rights |
| Approvals | App (passkey) or Telegram (only the user's chat id) | Default deny when the timeout ends: 2 hours by default, 10 hours for tasks marked overnight; the user is notified. Pushes, deletes and skills can be approved only in the app |
| AI tracing | Langfuse Cloud, EU region (Ireland), project "command-center", already set up; keys in a local `.env` | Only the app's wrapper sends traces; the Langfuse skills installed in the CLIs stay off for app runs, so nothing is counted twice. Secrets and personal data are masked before sending. Free plan: 50k units a month, 30 days of data. Self-hosted Langfuse stays an option: one setting in `.env` (the Langfuse address) switches it |
| App errors | Sentry, free tier, account already connected | Crashes and frontend bugs |
| Dead-man's switch | healthchecks.io (free) | Backend pings every 5 minutes; a missed ping alerts from outside the PC |
| Backups | Daily Postgres dump + `runs/` + `skills/` + `commands/` + `hermes/memory/` to a restic repository in the user's OneDrive folder `ArgusWatch-backup` (kept on the device, synced to the cloud by OneDrive); an external USB drive joins later as a second target | Encrypted by restic before it leaves the PC; the restic password only in `.env` (`RESTIC_PASSWORD`) and in the user's password manager. Kept 14 days; one restore tested. The `cli-auth` volume and n8n credentials are deliberately not backed up (login tokens): after a disk failure, CLI logins and n8n credentials are redone by hand, about 30 minutes |
| Boot | Tailscale runs as a Windows service in unattended mode; Docker Desktop starts at sign-in by its own "Start when you sign in" setting | No Windows auto-login: after a forced Windows Update restart, Docker Desktop starts only once the user signs in; the healthchecks.io heartbeat reports the gap |
| Notifications | Telegram bot through n8n | Approvals, problems, results |
| Runtime | Docker Compose with auto-restart | PC already set to never sleep on AC power; the worker container has limits in Docker Compose of about 6 CPUs and 8 GB, inside Docker's 16 GB, leaving room for Postgres, Redis, n8n and the app, so a runaway agent cannot freeze the PC |
| Aiakos | A module inside this app: `backend/aiakos/` with its own CLI | Built in Phase 5, on top of the core |
| Learner agent | Hermes Agent (Nous Research, MIT license), inside the worker container, from Phase 6 | Models: OpenRouter or Ollama only, never the Claude Pro login. Tools: only through this app's MCP server. Its own memory stays on, in `hermes/memory/`; its own cron and messaging gateway are off, because n8n schedules it and Telegram goes through n8n |
| Hermes memory rules | Notes about the user, projects and past sessions | No secrets or passwords; personal data deleted on the same schedule as scraped data; files open for the user to read and edit; backed up daily |
| Skill making | `hermes-skill-creator`, adapted from Anthropic's skill-creator (Apache-2.0) | Approved skills live in `skills/` in git; a skill never adds tools or permissions; Hermes drafts skills only from agents' own steps and the user's corrections, never from raw scraped or outside text; Minos, the reviewer agent, on a different model, reviews every proposal before the user sees it; Context Optimizer changes go through Minos the same way |
| Skill sharing | One library in `skills/` for every agent, listed in a skills index in Postgres | Each skill's header names who it is for and which model it was tested on; the orchestrator attaches matching skills to a task; an agent uses only skills tested on its own model |
| Projects folder | `C:\Projects\` | The only folder agents may touch |
| Language | Python 3.12 | Same as Ghostbuster |

## Changes

| Date | Change | Reason | Agreed |
| --- | --- | --- | --- |
| 2026-12-02 | The protected branch is `master`; every "never push to `main`" rule applies to `master` | The repo's default branch is `master` | User, 2 Dec |
| 2026-12-02 | The worker mounts `C:\Projects` as `/projects` read-write, ArgusWatch included; inside the container ArgusWatch's `.env` is hidden and `checks/locked/` is read-only | The week 4 self-building milestone needs ArgusWatch writable; secrets and locked checks stay out of the agents' reach | User, 2 Dec |
| 2026-12-02 | No Windows auto-login: after a forced restart, Docker Desktop starts only once the user signs in; healthchecks.io reports the gap | Avoids storing a Windows password; Tailscale already runs as a service | User, 2 Dec |
| 2026-12-02 | Build-time Claude Code: the project `.mcp.json` holds only GitHub (token read from `.env` by a header helper); Context7 and Sentry come from the claude.ai connectors; all other connectors, Claude Docs and claude-artifacts included, are blocked for this project | Fewer tools loaded, no duplicates, no personal connectors; the token stays only in `.env` | User, 2 Dec |
| 2026-12-02 | `runs/` is git-ignored | Run data is local; the daily backup covers it | User, 2 Dec |
| 2026-12-02 | Builder's locked-checks fence: tests go to `checks/proposed/<feature>/`, move to `checks/locked/` by `git mv` after approval; deny rules + PreToolUse hook in Claude Code (also blocking `.env`), Vibe project denylist, `git status` check after every Vibe run; the fence files (`.claude/settings.json`, `.claude/hooks/`, `.vibe/`) are deny-listed for the builder and changed only by the user | Shell commands can bypass a deny rule alone; the builder must not be able to loosen its own guards | User, 2 Dec |
| 2026-12-02 | Backup target: a restic encrypted repository in OneDrive (`ArgusWatch-backup`, always kept on this device), 14 days; an external USB drive later as a second target | Encrypted before it leaves the PC; uses storage the user already has | User, 2 Dec |
| 2026-12-02 | Every Vibe run uses `--worktree <branch>`, never without, so its project config and fences always apply | Vibe loads `.vibe/config.toml` only in trusted runs; a worktree run is always trusted | User, 2 Dec |
| 2026-12-02 | Until Vibe's headless mode can write while its denylist applies, Claude Code does the coding (option C). Retest the Vibe fence on every Vibe update | Vibe 3.2 headless: `--auto-approve` sets `bypass_tool_permissions` and skips the denylist (writes landed in the locked checks in a test); without it every write is refused; agent profiles may not set tool permissions | User, 2 Dec |
| 2026-12-02 | Vibe stays on the build team read-only (default approval policy, always `--worktree`, never `--auto-approve`/`--yolo`): draft mode (code as text), PR review before each PR (findings in the PR), test review of `checks/proposed/`, plan review of each week plan | A second opinion from a different model; tested: in default mode Vibe reads inside its worktree but every read outside it (file tool, search, shell, `../` path) is refused, so the real `.env` is out of reach | User, 2 Dec |
| 2026-12-02 | Docker Desktop starts at sign-in by its own "Start when you sign in" setting, not a Task Scheduler task | The setting was already on and does the same; one mechanism instead of two | User, 2 Dec |
| 2026-12-02 | Tailscale runs unattended | After a forced restart, the tailnet and the SSH backup path stay up before anyone signs in | User, 2 Dec |
| 2026-12-02 | Postgres 17 + pgvector and Redis 8, exact image versions pinned | Current majors; pinning keeps rebuilds repeatable | User, 2 Dec |
| 2026-12-02 | The worker hides every repo's `.env` under `C:\Projects`, not only ArgusWatch's (an empty read-only file over each, one compose line per repo) | Agents work on the user's other repos too; their secrets stay out of reach the same way | User, 2 Dec |
| 2026-12-02 | In the worker, `/home/agent` is a tmpfs, fresh on each start; only the CLI login folders (`~/.claude`, `~/.vibe`, agy's once known) persist, as sub-paths of `cli-auth` | Nothing an agent leaves in its home survives a restart; logins still persist | User, 2 Dec |
