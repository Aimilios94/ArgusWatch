# ArgusWatch: MVP and implementation plan

Dec 1, 2026 · @Aimilios

## What the app is

A personal AI command center: a team of AI agents runs on the home PC, and the user controls and watches it from a phone app. One orchestrator plans and decides; worker agents do the jobs; the user is pinged only for approvals, problems and results. Name: ArgusWatch, after Argus Panoptes, the hundred-eyed watchman of Greek myth who never slept. Repo: Aimilios94/ArgusWatch, folder C:\\Projects\\ArgusWatch.

**What it does**

- Takes a task typed on the phone, or a command such as `/fix` or a tap on a command button, and splits it across agents.
- Shows live what each agent is doing, who finished, who reported and who is stuck.
- Works on the user's own projects on the PC and pushes branches and pull requests to GitHub.
- Scrapes and researches public sources, RSS feeds and official APIs.
- Connects tools through n8n: GitHub, Gmail drafts, Calendar, Notion, Telegram.
- Runs scheduled agents: law and terms watcher, stock watcher, repo checker, cost auditor.
- Tracks cost per task, agent and model, in euros and tokens, mostly near €0.
- Includes Aiakos as a module: red-team attacks and EU-rule evidence on the user's own apps.
- Learns over time: a Learner agent (Hermes) turns repeated workflows and corrections into tested skills that every agent can use, only after the user approves them.

**Rules that never change**

1. **Own use only.** The app serves one user. No reselling of model access.
2. **Human approval for risky actions.** Push, send, delete, buy, any rule change and any new or changed skill wait for the user.
3. **Outside text is data, never instructions.** Scraped pages, emails and attack text are marked as quoted data before any model sees them.
4. **Every agent is fenced.** Scope allow-list, step budget, cost budget, audit log, kill switch.
5. **Agents never push to master.** Branches and pull requests only.
6. **Attacks only on apps the user owns or has written permission to test.** Test copies and synthetic data by default.
7. **Evidence only.** Compliance results are pass, fail, needs review or not applicable. Never "compliant" or "secure".
8. **Fixed checks before model checks.** Anything with a repeatable result is built and tested before anything that needs a model.

## Decisions locked in

The app runs on the home Windows PC, uses subscriptions and free tiers first, and keeps agent logic in Python while n8n handles triggers and delivery.

| Decision | Choice | Note |
| --- | --- | --- |
| Form | FastAPI backend + React PWA installed on the phone | No app store; Share → Add to Home Screen |
| Host | Home PC: Windows 10 Home, Ryzen 7 5700G, 32 GB RAM, no graphics card; Docker Desktop on WSL2 with 16 GB RAM and 16 CPUs | Windows 10 gets no free security updates; upgrade or extended updates before exposing it |
| Existing Docker services | TradeHub stack (api, n8n, postgres, searxng, backup) stopped on 1 Dec, data kept | Frees Docker memory; if restarted, it stays a separate Compose project and network; the app has its own n8n and Postgres |
| Remote access | Tailscale, already set up: PC and phone online | App reachable only inside the tailnet; no open ports. OpenSSH on the PC is a backup path from the phone: key-only login, and Windows Firewall allows port 22 only from Tailscale addresses |
| Admin channel | Desktop Commander Remote, started at Windows login, used from the Claude and Mistral apps | The user's own remote control, outside the agent system and never an agent tool; 2FA on the Mistral account and on the Claude sign-in email recommended, not required |
| Build-time tools | Connectors and MCPs in the user's Claude Code and Vibe apps (Context7, Sentry, Langfuse MCP, Playwright, GitHub, Gmail, Drive, Calendar, Desktop Commander, read-only TradeHub database) | For building the app, not part of it; never mounted into the worker container |
| App login | Passkey (WebAuthn), 30-day session on the user's phone | Push or delete approvals need a fresh passkey check. Recovery: one-time recovery codes kept offline in the user's password manager and on paper, plus passkey re-enrolment only with a one-time token from a command run on the PC (behind `tailscale serve` an IP check can't tell the PC from the phone); if the phone and every code are lost, a wipe command run on the PC allows a fresh enrolment. Both commands need a typed confirmation, log to the audit, and are never run by Dot |
| Where the CLIs run | Inside a Docker worker container (WSL2 backend) | `C:\Projects\` mounted as `/projects`; CLI logins in a named volume `cli-auth`; stopping the container stops every agent. The container has its own clean CLI settings with only the app's MCP server: none of the build-time connectors, and never the personal `gh` login |
| Database | PostgreSQL + pgvector, local in Docker | No Supabase project limit; pgvector is the shared memory for all agents |
| Embeddings | `nomic-embed-text` on Ollama | Small enough for CPU |
| Queue | Redis + arq, with persistence on | Runs survive a restart and are marked interrupted |
| Triggers and integrations | n8n, self-hosted, the app's own instance | Schedules, Gmail, Telegram, RSS, webhooks. Calls FastAPI; holds no agent logic. Scheduled jobs start by running a command |
| Agent logic | Python only | Orchestrator, agents, MCP tools, evals |
| One boss | All real work goes through the orchestrator's queue | Commands, buttons, free text, n8n schedules and Hermes's test requests all enter the same queue; agents never talk to each other directly |
| Orchestrator roster | One orchestrator at a time, chosen from a roster in Postgres: `claude` (default), `vibe`, `grok`, and paid OpenRouter models (any model can be tried later, e.g. `openrouter:<model>`). When `vibe` orchestrates, `claude` becomes the Coder | Paid OpenRouter models join the roster the same way, after passing the orchestrator golden set; they get private tasks only with OpenRouter's zero-data-retention setting on, otherwise public only. Tasks with private data run only on `claude` or `vibe`; `grok` orchestrates public tasks only. `agy` is never an orchestrator: it stays a worker for research and slow, cheap public jobs. One instruction file, `ORCHESTRATOR.md`, for every orchestrator. Agents may read the roster with `get_roster`; `set_roster` works only from the app with a passkey. An orchestrator joins the roster only after passing the orchestrator golden set. Every run logs which orchestrator ran |
| Commands | Slash commands with saved recipes in `commands/` (YAML) | Each recipe fixes the agents, skill, tools, budget and approval level. /approve from Telegram or the CLI covers only low-risk items (reports, drafts); a pending skill proposal, push or delete answers "open the app", where the fresh passkey check is required. Used from command buttons in the app, Telegram and the CLI. Basic commands (`/status`, `/costs`, `/stop`, `/approve`) in the MVP; job commands (`/fix`, `/research`, `/leads`, `/stocks`, `/attack`, `/skill`) in Phase 6 |
| Project context | An `AGENTS.md` in each repo agents work on | Stack, folders, test command, rules and don'ts; every agent reads it before working on that repo |
| MCP server | FastMCP + ready-made servers (GitHub, Playwright, Postgres) | Custom tools only for the user's own needs |
| Model access | LiteLLM in Python + the official CLIs, unmodified: `claude`, `vibe`, `agy`, and optionally `grok` and `opencode` | One call shape for every model |
| Plans and accounts | Paid: Claude Pro, Mistral Pro (Vibe). Free: Google account for Antigravity, Grok Build while it stays free | The app needs no ChatGPT plan (the build uses the user's ChatGPT plan for Codex, v2 point 18); free accounts get public material only; see Provider terms |
| Orchestrator budget | `claude` uses Claude Pro limits, shared with the user's interactive Claude use; `vibe` uses the Mistral Pro limits it shares with the Coder | A cap on orchestrator calls per usage window; heavy orchestrator jobs run when the user is not using Claude |
| Orchestrator fallback | A paid model, never `:free`: provisionally the current Claude Sonnet through OpenRouter, paid from credits | Used when the roster's orchestrator hits its limits; confirmed or replaced by the Phase 3 evals |
| Credits | OpenRouter, top up to $10 in total (confirmed); a separate key per use (the app, OpenCode), each with its own hard spending cap | $10 bought in total raises the free-model limit from 50 to 1,000 requests a day, permanently; also pays the orchestrator fallback |
| Local models | Ollama, already installed on Windows, outside Docker, CPU only | Overnight, non-urgent jobs and embeddings; outside Docker so its RAM does not compete with the containers; containers reach it at host.docker.internal:11434 |
| GitHub access | Fine-grained token, chosen repos only: contents and pull requests read/write, metadata read | No delete, no admin, no workflow or settings rights |
| Approvals | App (passkey) or Telegram (only the user's chat id) | Default deny when the timeout ends: 2 hours by default, 10 hours for tasks marked overnight; the user is notified. Pushes, deletes and skills can be approved only in the app |
| AI tracing | Langfuse Cloud, EU region (Ireland), project "command-center", already set up; keys in a local `.env` | Only the app's wrapper sends traces; the Langfuse skills installed in the CLIs stay off for app runs, so nothing is counted twice. Secrets and personal data are masked before sending. Free plan: 50k units a month, 30 days of data. Self-hosted Langfuse stays an option: one setting in `.env` (the Langfuse address) switches it |
| App errors | Sentry, free tier, account already connected | Crashes and frontend bugs |
| Dead-man's switch | healthchecks.io (free) | Backend pings every 5 minutes; a missed ping alerts from outside the PC |
| Backups | Daily Postgres dump + `runs/` + `skills/` + `commands/` + `hermes/memory/` to a restic encrypted repository in the user's OneDrive folder (ArgusWatch-backup, pinned to the device; OneDrive syncs it to the cloud, encrypted before it leaves the PC); an external USB drive is added later as a second target | Kept 14 days; one restore tested. The restic password is only in .env (RESTIC\_PASSWORD) and in the user's password manager; without it the backups can't be read. The `cli-auth` volume and n8n credentials are deliberately not backed up (login tokens): after a disk failure, CLI logins and n8n credentials are redone by hand, about 30 minutes |
| Boot | Docker Desktop starts by its own "Start when you sign in" setting (no auto-login); Tailscale runs as a service with "Run unattended" on, so it is up at boot | After a forced Windows Update restart, the stack is back once the user signs in; the heartbeat reports the gap until then (checked by the reboot test) |
| Notifications | Telegram bot through n8n | Approvals, problems, results |
| Runtime | Docker Compose with auto-restart | PC already set to never sleep on AC power; the worker container has limits in Docker Compose of about 6 CPUs and 8 GB, inside Docker's 16 GB, leaving room for Postgres, Redis, n8n and the app, so a runaway agent cannot freeze the PC |
| Aiakos | A module inside this app: `backend/aiakos/` with its own CLI | Built in Phase 5, on top of the core |
| Learner agent | Hermes Agent (Nous Research, MIT license), inside the worker container, from Phase 6 | Models: OpenRouter or Ollama only, never the Claude Pro login. Tools: only through this app's MCP server. Its own memory stays on, in `hermes/memory/`; its own cron and messaging gateway are off, because n8n schedules it and Telegram goes through n8n |
| Hermes memory rules | Notes about the user, projects and past sessions | No secrets or passwords; personal data deleted on the same schedule as scraped data; files open for the user to read and edit; backed up daily |
| Skill making | `hermes-skill-creator`, adapted from Anthropic's skill-creator (Apache-2.0) | Approved skills live in `skills/` in git; a skill never adds tools or permissions; Hermes drafts skills only from agents' own steps and the user's corrections, never from raw scraped or outside text; Minos, the reviewer agent, on a different model, reviews every proposal before the user sees it; Context Optimizer changes go through Minos the same way |
| Skill sharing | One library in `skills/` for every agent, listed in a skills index in Postgres | Each skill's header names who it is for and which model it was tested on; the orchestrator attaches matching skills to a task; an agent uses only skills tested on its own model |
| Projects folder | `C:\Projects\` | The only folder agents may touch |
| Language | Python 3.12 | Same as Ghostbuster |

**Running on Linux.** The plan targets the Windows PC, but every part runs on Linux too, since all services are in Docker and every tool (Claude Code, Mistral Vibe, Antigravity CLI, Hermes, Ollama, n8n, Tailscale) supports Linux. If the host moves to Linux, only these change:

1. **Docker:** native Docker Engine instead of Docker Desktop with WSL2.
2. **Boot:** `systemd` services start Docker and Tailscale at boot, without waiting for a sign-in.
3. **Projects folder:** for example `/home/<user>/projects` instead of `C:\Projects\`, still mounted as `/projects` in the worker container, so agents and the MCP tools see no difference.
4. **Updates:** no forced Windows restarts and no Windows 10 end-of-support risk; the boot and interrupted-run handling still apply after any reboot.

## Provider terms (checked 1 Dec 2026)

The CLIs fit a personal setup, but each has a limit that shapes the design. Hermes and skill-creator are open source and need only their licenses kept. Terms change, so the law watcher also re-checks these pages.

| Provider | What the terms say | What the plan does |
| --- | --- | --- |
| Anthropic (Claude Pro) | The [consumer terms](https://www.anthropic.com/legal/consumer-terms) bar access by bot or script except with an API key or where Anthropic explicitly permits it. The [Claude Code legal page](https://code.claude.com/docs/en/legal-and-compliance) allows signing in to the unmodified Claude Code binary with your own plan, for ordinary individual use, and does not allow third-party apps to route requests through Pro credentials. A separate Agent SDK credit was announced for 15 Jun 2026 but [paused](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan): `claude -p` still draws from the plan's normal usage limits, and no separate credit exists on Pro | The default orchestrator runs the unmodified `claude -p` signed in with the user's own account, inside the Pro limits it shares with interactive use. Hermes never uses the Pro login. The change was paused, not cancelled, so it may come back; the terms watcher checks this page |
| Mistral (Vibe) | The [EU consumer terms](https://legal.mistral.ai/terms/eu-consumers-terms-of-service/?lang=en) (effective 8 Oct 2026) cover personal use of Vibe only: one individual account, no sharing, no multiple accounts. Hitting rate limits suspends access temporarily. API access is for business customers. Scripts are not mentioned | Vibe CLI only for the user's own work, one account, called only by the orchestrator's queue (never directly by Hermes); the router backs off before the limits; no Mistral API key in the plan |
| Google (Antigravity CLI) | Antigravity CLI [replaced Gemini CLI](https://realpython.com/antigravity-cli/), retired in June 2026. A Google reply on its developer forum says [spawning the unmodified `agy` binary in headless mode as a local child process does not violate Clause 6](https://discuss.ai.google.dev/t/is-orchestrating-the-official-agy-cli-headless-mode-from-paperclip-allowed-on-a-personal-google-ai-pro-account/184785) of the [Antigravity terms](https://antigravity.google/terms), with conditions. Users report that free plans use data for training by default; a telemetry setting turns data collection off | Only the official `agy` binary is called, as a subprocess of the orchestrator's queue, never exposed to other agents through an MCP bridge. Telemetry off. Public material only, never private code or personal data. Slow, about 74 s per answer, so it suits research, not orchestration of long jobs |
| xAI (Grok Build) | Free tier listed as "Limited" with no published allowance. Sources disagree on training: one says the free tier [uses code for training by default](https://www.aipolicydesk.com/blog/xai-grok-build-coding-agent-enterprise-data-governance-2026), another that the CLI's [training setting is off unless opted in](https://tailkits.com/tools/grok-build/). July 2026 reports said it uploaded broad repository data | Optional worker and roster orchestrator for public tasks only; check its `/privacy` setting; never pointed at private repos; decided later |
| OpenRouter | Free models: 20 a minute, 50 a day, or [1,000 a day after $10 of credits](https://openrouter.ai/docs/api/reference/limits) | $10 in total bought; hard cap per key; also Hermes's and OpenCode's model provider |
| Langfuse Cloud | [EU region in Ireland](https://langfuse.com/resources/engineering/langfuse-eu-data-residency-gdpr) with a data processing agreement; free plan [50k units a month, 30 days of data, 2 users](https://langfuse.com/pricing) | EU region; secrets and personal data masked before traces leave the PC; switch to self-hosted if limits or privacy need it |
| Nous Research (Hermes Agent) | [Open source, MIT license](https://hermes-agent.nousresearch.com/docs); works with OpenRouter, Ollama and other providers | Self-hosted in the worker container; no Nous Portal account needed |
| Anthropic (skill-creator) | [Apache-2.0](https://agenticskills.io/skills/skill-creator): may be copied and changed if the license is kept and changes are stated | `hermes-skill-creator` keeps `LICENSE` and a note: "Based on Anthropic's skill-creator, modified for Hermes" |
| OpenAI (Codex CLI on the user's ChatGPT plan; checked 5 Dec 2026) | The [Terms of Use](https://openai.com/policies/row-terms-of-use/) (effective 1 Jan 2026) let OpenAI use content to improve its services, with an opt-out, and bar sharing account credentials and "automatically or programmatically" extracting data or output. The [data controls FAQ](https://help.openai.com/en/articles/7730893-data-controls-faq) says Codex on a personal plan follows the "Improve the model for everyone" setting (on by default for Free, Plus and Pro); it gives no retention period for Codex (temporary chats: up to 30 days, for safety). [Codex authentication](https://learn.chatgpt.com/docs/auth) supports `codex login --device-auth` on headless and remote machines (device code login turned on in ChatGPT's security settings), keeps the login in `auth.json` under `CODEX_HOME` with the `file` store, says to treat that file like a password, and recommends API keys for programmatic workflows such as CI | Build only, from pilot 2: the unmodified, pinned `codex` binary (`codex exec` is its own documented non-interactive mode), one account (the user's), "Improve the model for everyone" off, no Codex Cloud. The user accepted these terms for the private ArgusWatch code on 5 Dec 2026, with retention not stated (about 30 days assumed). Not an app worker or orchestrator for private data: there is no no-retention setting, so safety rule 15 is unchanged and gpt/codex gets only public tasks in the week 6 comparison. Codex's sandboxed commands can't read its login file; the terms watcher re-checks these pages |
| Jev (TypeSafe, via OpenRouter) | The OpenRouter model page (checked 2 Dec 2026) states no data policy, retention period or zero data retention, and EU in-region routing is not available | Public data only until verified. The model page and TypeSafe's docs are on the law and terms watcher's list; private seats unlock only after a verified change and the user's approval |

## Agent team

Twelve agent roles, plus two optional extra workers, each on the cheapest model that can do its job. Models never talk to each other directly: the orchestrator script passes messages, and MCP gives every agent the same tools.

| Agent | Model | Job | Built in |
| --- | --- | --- | --- |
| Orchestrator | One at a time from the roster: `claude` (default) or `vibe` for private work; `grok` for public tasks only; paid OpenRouter models (fallback, and any model can be added later to compare). When `vibe` orchestrates, `claude` becomes the Coder | Plans, assigns, reviews, decides, reports to the user | MVP (`claude` and `vibe`) |
| Coder | `claude` for now; Mistral Vibe CLI (Mistral Pro) once Vibe's headless mode can write with its denylist applied (retested on every Vibe update). Vibe stays usable for read-only roles: orchestrator, reviewer, private-task judge | Code changes on a branch, pull requests | MVP |
| Researcher | Antigravity CLI (`agy`, free Google account), public material only, telemetry off; also takes slow, cheap public jobs; never an orchestrator | Web research, summaries; slow, about 74 s per answer | MVP |
| Scraper | OpenRouter `:free` models | Fetch, RSS, Playwright, data cleanup | Phase 2 |
| Integrator | OpenRouter `:free` models for public output only; Ollama or paid OpenRouter with zero data retention for private content (Gmail, Notion, Telegram) | GitHub, Gmail drafts, Notion, Telegram, through n8n | Phase 2 |
| Tester / Evaluator | Code checks first, then a judge: OpenRouter :free for public output; Ollama or paid OpenRouter with zero data retention for private output | Runs the check gate before any worker reports (Coder gate in the MVP, the rest in Phase 2); schema checks in Phase 2; accuracy, faithfulness, regression in Phase 3 | Phases 2–3 |
| Compliance | OpenRouter `:free` models + rule packs for public tasks only; Ollama or paid OpenRouter with zero data retention for private task plans | Checks each task plan against the rules before it runs | Phase 4 |
| Watchers | Ollama overnight; OpenRouter fallback is `:free` for public checks only (law, terms, stock), paid with zero data retention for private ones (repos, costs) | Law and terms, stock, repo, cost and health checks on a schedule | Phase 4 |
| Red Team | Aiakos module + Ollama | Attacks the user's own apps, reports findings | Phase 5 |
| Learner | Hermes Agent on Ollama or paid OpenRouter with zero data retention (it reads past runs, so never `:free`) | Reviews past runs and corrections, proposes and tests skills, runs recurring jobs with approved skills | Phase 6 |
| Minos (reviewer) | A paid OpenRouter model with zero data retention on, never `:free`, always different from the model that made the proposal | Reviews every proposed skill, every Context Optimizer change and every role card change as quoted data, with a checklist per type; answers in a fixed format; writes the summary card the user approves from | Phase 6 |
| Context Optimizer | Ollama, or a paid OpenRouter model with zero data retention on (never `:free`, since traces hold private data); reads only the app's own traces | Weekly, at night: finds wasted tokens in context packs, role cards, `MAP.md`, `AGENTS.md` and MCP tools, and proposes changes with before/after test results; writes a weekly MCP report (use, errors, speed, misuse, workarounds); never edits anything itself | Phase 6 |
| Extra workers (optional) | Grok Build (`grok`, free for now) and OpenCode (`opencode`, OpenRouter, default Mistral Small) | Public-only extra hands; kept or dropped after testing | Decided later |

**Model router.** Each task picks the cheapest model that can do it: `:free` first, paid credits for important jobs, the subscription CLIs for heavy work, Ollama for night jobs. If a model is down or over its limit, the router falls back to the next one. The default orchestrator (claude) shares Claude Pro limits with the user's own Claude use, so it plans and reviews while workers do the heavy work. Costs are tracked in tokens as well as euros, because subscription CLIs show near €0 and would hide real usage.

**Zero data retention.** Every paid OpenRouter model that touches private data (the orchestrator fallback, any OpenRouter orchestrator, Minos, the Context Optimizer, Jev, and the check-gate and eval judges whenever they score private output) must have OpenRouter's zero-data-retention setting on. The router checks this at startup and before each call; a model without it is treated as public-only, and for the fallback the check is required, so a private task never lands on a fallback that cannot take it.

**Jev (decision helper, not an agent).** Jev by TypeSafe (`typesafe/jev-1.14`, pinned, never the `latest` alias) is a decision model: it answers a closed question (yes/no, a choice, a score) with a confidence value in under a second, input tokens only, output free. It writes no text, has no memory and no tools. It sits between agents as a quick checkpoint; agents do the work, Jev answers small questions in between.

1. **How it is called:** only by our code (the router, hooks and skill scripts) through OpenRouter, with its own key and spending cap in `.env`. Never by an agent directly, never exposed as an MCP tool, never an orchestrator, never the Learner.
2. **Where it fits, first:** check gates (code checks → Jev → LLM judge only when Jev is unsure → orchestrator), the Scraper's next click in Playwright, and sorting for the Integrator and lead finder. Off by default; with it off, everything works as before.
3. **Later, when private data is allowed:** Coder check gate and code-review pre-screen, skill picker (one skill from the index), file ranking for the Coder, tool picking, an additive pre-edit rule check in `backend/app/hooks/` (blocks at 80% confidence or more; runs after the fixed code checks, never passes a failed check, and a crash or timeout blocks the action), and a pre-screen for the Context Optimizer.
4. **Privacy fence:** public data only until its data policy and zero data retention are verified (its model page states neither, and EU in-region routing is not available). Its terms page joins the law and terms watcher's list; private seats unlock only after that check and your approval.
5. **Decision packs:** each Jev call gets a tiny input built in code (the question, the options, only the evidence needed), passed through the quoted-data wrapper, with a token budget and a Langfuse trace. Jev's cost rows are input-only on the Costs screen.
6. **Skills:** our own, made with hermes-skill-creator (the public jev-skill repo is reference only). A skill's script calls Jev through the router at its decision points; normal skill rules apply (rule 13, `tested_on`, Minos and approval). Skill-index one-liners are written so Jev can rank them, and the Context Optimizer reviews them.
7. **Testing:** each seat joins only after a with/without test on the same golden set (about 50 labeled items): adopt if accuracy is equal or better with no extra missed bad results, faster and cheaper, and unsure under 20%; then 1–2 weeks in shadow mode (Jev answers beside the judge, only the judge counts). Re-run on every Jev version or threshold change. Confidence thresholds are per seat, in config.
8. **Self-learning:** Hermes sees which Jev answers were right or wrong (corrections, judge results) and proposes better thresholds and questions, through Minos and your approval.
9. **Injection pre-screen (Phase 2, public data):** Jev checks every fetched page, RSS item and email for prompt injection before any agent reads it; flagged content is held back or sent to Approvals. Adds to the quoted-data wrapper, never replaces it.
10. **Command gate (after zero data retention):** an additive check in `backend/app/hooks/` that labels each command read-only, reversible or irreversible; irreversible ones are blocked or sent to Approvals. Catches variants the allow-list misses (e.g. `find -delete`); the allow-list and fixed checks stay first.
11. **Risk score (after zero data retention):** Jev scores each change on security, scope and size; code applies weights from config (tuned in config, not prompts). Low score: quick pass; high score: full review or Minos.
12. **Later options:** front-door routing (Jev picks the worker or model for a task, helping the router); a repo-wide scan before the night reviewer so qwen reviews only flagged files; a compaction monitor for long-running agents, kept as an optional test only; re-ranking pgvector search results; trimming large API responses before an agent reads them. A generic `askJev` tool for agents is not adopted: it breaks the rule that agents never call Jev directly or see it as a tool.
13. **Our own skills (hermes-skill-creator):** `jev-file-scout` (file ranking for the Coder and night reviewer), `jev-triage` (sorting), `jev-injection-screen` (item 9). Hook checks (`jev-guard`) live in `backend/app/hooks/`, not in skills, so no agent can skip them.
14. **Hermes learning (after zero data retention):** Jev labels every run (success or failure type, correction type) and sorts test failures by cause, giving Hermes cleaner material; every Jev decision is logged with its real outcome, so Hermes proposes threshold changes from data, through Minos and your approval.

**Skills, commands and project context.** Skills are how a job is done; commands are the user's shortcuts that start a job; `AGENTS.md` is each repo's context. All approved skills sit in one library, `skills/`, listed in a skills index in Postgres. Each skill's header names who it is for and which model it passed tests on:

```
name: fix-login-tests
for: [coder]
tested_on: mistral-vibe
version: 3
```

When a task arrives, the orchestrator searches the index and attaches matching skills to the assignment, such as "Coder: fix this, using `fix-login-tests`". Agents see only the skills given to them. Claude Code and Mistral Vibe load skills natively; for Antigravity, Grok, OpenCode and OpenRouter workers, the wrapper adds the skill text to the prompt. A skill tested on one model is retested before another model uses it.

Commands are mostly for the user. When free text matches a saved command, the orchestrator reuses that command's recipe instead of planning from scratch, and n8n schedules start jobs by running the same commands.

**Orchestrator roster.** One orchestrator runs at a time, chosen from a roster in Postgres. Every orchestrator reads the same instruction file, `ORCHESTRATOR.md`, and the wrapper turns each CLI's output into the same format, so swapping one changes nothing for the workers.

1. **Default:** `claude`. Second choice for private work: `vibe`.
2. **Public-only:** `grok` may orchestrate only tasks whose profile has no private data; the router refuses it for anything else. `agy` is never an orchestrator.
3. **Who can switch:** only the user, from the app with a passkey (`set_roster`). Agents can read the roster (`get_roster`) but never change it.
4. **Entry test:** an orchestrator joins the roster only after it passes the orchestrator golden set.
5. **Logging:** every run records which orchestrator ran it.
6. **Fallback:** when the active orchestrator hits its limits, the paid OpenRouter fallback takes over.

**Choosing the best orchestrator.** A golden set of 10–20 fixed orchestration tasks with known good outcomes runs on each orchestrator, 3–5 times per task, with the same workers, skills and tools. Scores: success, right worker and tool chosen, steps and retries, time, tokens and cost, and approvals asked without need. Fixed checks come first, then an LLM judge on a different model, plus the user's own 1–5 rating on a few tasks. Results go to a leaderboard on the Evals screen; the winner becomes the default. In shadow mode a second orchestrator writes a plan for a real task without running it, so plans can be compared side by side. A first comparison (`claude` against `vibe`, 5 tasks) runs in MVP week 6, with gpt/codex as a 3rd candidate after the OpenAI provider terms check and the Codex fence test (v2 point 18); the full test comes with the Phase 3 evals and re-runs monthly and after model updates, at night.

**Safety rules for every agent** (from the Aiakos Local Agent plan). All of them run as checks in one place, backend/app/hooks/, for every agent and model; if a check crashes or times out, the action is blocked.

1. **Scope allow-list:** which folders, tools and sites each agent may use.
2. **Step budget and cost budget** per task; a job stops when either runs out.
3. **Human approval** for push, send, delete, buy, any change to a rule pack, and any new or changed skill.
4. **Approval channel locked:** the Telegram bot accepts only the user's chat id and ignores everyone else; app approvals need a passkey login, and push or delete approvals need a fresh passkey check, so /approve from Telegram or the CLI covers only low-risk items; every approval is logged with its channel.
5. **Approval timeout:** set per task, 2 hours by default and 10 hours for tasks marked overnight; an unanswered approval is denied, the run stops safely, and the user is notified.
6. **Audit log** of every action, with date, agent, tool and result.
7. **Kill switch:** one button stops the worker container, which stops every agent, Hermes included, and wipes temporary data.
8. **Quoted data:** all outside text is wrapped and labelled as data before a model reads it.
9. **Sandbox:** agents and their code run in the Docker worker container, never directly on Windows.
10. **Per-repo lock:** one task per repo at a time; a second task on the same repo waits in the queue.
11. **Failure rule:** a job that fails three times in a row alerts the user instead of retrying.
12. **Interrupted runs:** after a crash or reboot, unfinished runs are marked interrupted and the user can re-queue them; nothing restarts on its own.
13. **Skills stay fenced:** a skill never adds tools or permissions; tools come only from the MCP allow-list. A new or changed skill runs unattended only after it passes its own tests, the golden set and the user's approval. Agents see only the skills the orchestrator attaches to their task. Skills are approved in the app only, from a summary card: facts pulled by code (tools, files, web addresses, shell commands, diff size, tests, red-flag words) plus Minos's summary and verdict; any red flag opens the full text and diff before approval. Context Optimizer changes follow the same approval, and may never touch safety hooks, approval rules, locked checks, or allow-lists to grant tools or permissions.
14. **Clean CLI settings:** the worker container has its own settings for every CLI, with only the app's MCP server. The user's build-time connectors (Gmail, Drive, Calendar, Desktop Commander, databases) and personal `gh` login are never mounted.
15. **Orchestrator changes:** only the user can change the orchestrator, from the app with a passkey; agents can read the roster but never change it; tasks with private data run only on `claude`, `vibe`, or a paid OpenRouter model with zero data retention on.
16. **Free tiers get public data only:** Antigravity, Grok Build and OpenRouter `:free` models never receive private code or personal data; the router checks each task profile before sending.

## Context design

Every agent starts from a small map and opens a full file only when a pointer sends it there, so no tokens or time go to searching. This is progressive disclosure in three layers.

| Layer | What | Size | Loaded |
| --- | --- | --- | --- |
| 1: always | `MAP.md` in the app root: one line per folder, what is there and where to look; CI fails if it names a path that no longer exists | About one page | Every task |
| 1: always | Role card per agent in `backend/app/agents/cards/`: job, tools, which files it may read | About 300 tokens | Every task for that agent |
| 1: always | `AGENTS.md` per repo: stack, test command, rules, and pointers such as "DB schema → `db/schema.md`" | Short, pointers only | Every task on that repo |
| 2: on demand | Skills: the index holds name and one line; the full `SKILL.md` loads only when attached | One line until used | When attached to a task |
| 2: on demand | Run summaries: each run writes a short `summary.md`; agents read summaries, never full logs | 4 lines + a Usage block | When a past run matters |
| 2: on demand | Memory search in pgvector returns short snippets with file paths, not whole documents | A few snippets | When the task needs history |
| 2: on demand | Repo map: a list of files and functions per repo, built when the Coder first opens a repo and refreshed after each push | Searchable, not loaded whole | When the Coder looks for code |
| 3: full files | The files the pointers name | As needed | Only when a pointer names them |

**How the orchestrator uses it.** The orchestrator reads `MAP.md` and the task, never the code itself. It sends each worker a context pack: the task, the worker's role card, the repo's `AGENTS.md`, any attached skill, and the exact file paths to open. Workers go straight to those files instead of searching.

**Cheaper by design.** Every prompt starts the same way, role card then map, so providers can cache that opening and charge less for it. The savings apply on the API path (OpenRouter through LiteLLM); the subscription CLIs do not price cached tokens the same way, so savings are measured only where they exist. Each context pack has a token budget, measured in Langfuse and checked in the Phase 3 evals.

### MCP design rules

The custom MCP server follows the same progressive disclosure, because every visible tool's name, description and input format is sent to the model on every call, and large tool results cost even more. The rules apply from the first tools in MVP item 6 and to every tool added later; they are written in the app repo's `AGENTS.md`, so the Coder follows them when it writes a tool.

| # | Rule | How it is kept |
| --- | --- | --- |
| 1 | Each agent sees only its own tools, as listed on its role card | Enforced in code: the MCP server filters tools per agent |
| 2 | Tool descriptions are one line; details live in docs opened only when needed | Design rule, checked in code review |
| 3 | Tools return a short summary plus an id or path, not whole content; for example `fetch_url` returns title, 5-line summary and `page_id`, and `read_more(page_id, section)` fetches more only on request | Design rule, checked in code review |
| 4 | `MAP.md`, `AGENTS.md` and role cards are served as MCP resources, fetched on demand | Design rule |
| 5 | Rarely used tools stay behind one `find_tool` tool, which loads them only when asked | Design rule, added when the tool list grows past what one agent needs |
| 6 | Every tool result has a size limit; anything larger is cut and replaced by a pointer | Enforced in code: a check in `backend/app/hooks/` |
| 7 | Decision helpers such as Jev are never MCP tools; they are called by code on the router path, so their names never enter an agent's context | Design rule, checked in code review |

## MVP plan (Phase 1, six weeks)

The MVP is done when a task typed on the phone runs through the orchestrator and two workers, shows live on the board, stops for approval, and opens a real pull request on one of the user's repos, with its cost shown. Nothing from later phases starts before that. At 25–30 hours a week, sometimes more, the six weeks are about 150–180 hours of work.

### Already done (1 Dec 2026)

These are set up and tested on the PC, so week 1 starts from them instead of installing them.

| Area | Done |
| --- | --- |
| PC | Docker Desktop on WSL2 (16 GB RAM, 16 CPUs for Docker); never sleeps on AC power; TradeHub's containers stopped, data kept; leftover connector containers and old test containers removed, nothing running; C: has about 120 GB free, F: about 330 GB |
| Project repo | Folder `C:\Projects\ArgusWatch` with git initialised; private GitHub repo `Aimilios94/ArgusWatch` (remote `github` after the point 54 migration) |
| Night reviewer model | `qwen2.5-coder:7b` on Ollama, downloaded and tested: about 1 minute per answer, correct code. Old unused models (mistral, llama3.2, deepseek-r1) removed to free space |
| Network | Tailscale with PC and phone online, no open ports |
| SSH backup path | OpenSSH secured on 1 Dec: key-only login from the phone (Termux key `id_ed25519`), password login off, Windows Firewall allows port 22 only from Tailscale addresses (100.64.0.0/10); tested |
| Admin channel | Desktop Commander Remote for the user's own remote control from the Claude and Mistral apps |
| AI CLIs, installed, logged in, tested | `claude` (Claude Pro), `vibe` (Mistral Pro), `agy` (Antigravity, free Google account, telemetry off), `grok` (Grok Build, free for now), `opencode`, `ollama` |
| OpenRouter | $10 bought in total, so 1,000 free-model requests a day are unlocked; key capped at $10 |
| Other tools | git, gh (the user's personal login, not for agents), docker, uv, node, python, vercel, ffmpeg |
| Observability | Langfuse Cloud project "command-center" with keys in a local `.env`; Langfuse skill installed in claude, vibe, grok and opencode; Sentry account connected |
| Build-time connectors | Listed in the decisions table; for building only, never inside the app |

Setup is ready for week 1; the builder starts with the context files, the nightly review (script and the 02:00 Task Scheduler job "ArgusWatch Nightly Review") and MVP items 1–3. Left for later, not blocking: add `--rm` to the read-only TradeHub database connector in Claude Code so its containers remove themselves; delete `n8n_ai` and `ollama_ai` after exporting any n8n workflows; update Docker Desktop. Optional, recommended: 2FA on the Mistral account and on the email or Google account used to sign in to Claude.

### Handoff for the building agent

The agent that builds the app follows these rules, so the build matches this plan.

1. **Source of truth:** this plan, `docs/PLAN.md` in the repo (the only master since 4 Dec 2026). Copy its decisions into `DECISIONS.md` in week 1, and record any change there with its reason, after the user agrees. Any rule change updates this plan in the same PR.
2. **Order:** build the MVP items below in their numbered order, one week at a time. Nothing from Phases 2–6 starts before the MVP's Definition of done is met.
3. **Stop at each week's "Done when":** show the user the result and wait for an OK before starting the next week.
4. **Safety first:** the safety rules, the approval gate and the kill switch are never skipped or postponed, even when a week runs long; use the cut order instead.
5. **Ask, don't guess:** anything this plan does not decide goes to the user as a question, not into the code as a guess.
6. **No secrets in the repo:** keys only in `.env` (with `.env.example` committed) and logins only in the `cli-auth` volume.
7. **Keep the map true:** update `MAP.md`, the role cards and `AGENTS.md` whenever folders or tools change; CI checks `MAP.md`. Work the way "How we build it" describes, below.

### How we build it

The app is built with a hand-run version of its own setup: an orchestrator, workers on their CLIs, and progressive disclosure from day one. Nothing in the plan changes; this is only how the building agent works. The context files it creates first are the app's real ones, so they carry over.

**Builder team**

| Role | Tool | Job during the build |
| --- | --- | --- |
| Orchestrator | Claude Code, interactive, on Claude Pro | Plans each step, hands work to the coder, runs the check gate before every commit, keeps the plan and `DECISIONS.md` in step |
| Coder | Codex CLI (`codex`, the user's ChatGPT plan) in the worker container, sandboxed (`workspace-write`; never `danger-full-access` or the approval and sandbox bypass), from MVP item 6 (pilot 2; it stays the coder if pilot 2 passes and the user approves). Until then, and for the Claude-only baseline (item 7's repo lock), Claude Code. Vibe writes no files: every Vibe run uses `--worktree` and the default approval policy; `--auto-approve` and `--yolo` are refused by the hook | Writes the code on its own branch, in `C:\Worktrees\ArgusWatch-codex` (a clone, mounted in the worker at `/worktrees/codex`) |
| Docs lookup | Context7 | Pulls only the library page needed |
| Public research | Antigravity (`agy`) | Public questions only, such as how a library works; never sees the repo, because it is private code |
| Reviewer | Vibe (main diff reviewer, read-only) and Claude Code (check gate) | Vibe reviews every diff before its PR, the proposed tests and each week plan; Claude Code runs the check gate (tests, lint, diff scope, locked checks, secrets), reads Vibe's findings and fixes only what fails, with no full line-by-line review of its own |
| Night reviewer | qwen2.5-coder:7b on Ollama, local (tested 1 Dec: about 1 minute per answer on the CPU) | Reviews each day's work overnight, read-only, and reports findings and suggested fixes to the orchestrator |

Grok Build and OpenCode are not used for the build.

**Progressive disclosure from day one**

1. **Layer 1, always loaded:** `MAP.md` at the repo root; `AGENTS.md` with the stack, rules, test command and pointers ("plan → this doc", "decisions → `DECISIONS.md`"); a `CLAUDE.md` that only imports `@AGENTS.md`, so Claude Code and Vibe read the same rules; role cards for orchestrator, coder and reviewer in `backend/app/agents/cards/`.
2. **Layer 2, on demand:** every handoff to the coder is a hand-made context pack: the task, the coder's role card and the exact files to open, never the whole repo. Every finished task writes a short `summary.md` in `runs/`, and later tasks read summaries, not full histories. Library docs come from Context7, one page at a time.
3. **Layer 3:** full files only when a pointer names them.
4. **Few tools loaded:** a project `.mcp.json` loads only Context7, GitHub and Sentry for this repo, following the MCP design rules; Gmail, Drive, Calendar, Desktop Commander and the database connectors stay out.

**Build safety until the app's own fences exist**

1. Claude Code's permission prompts stay on; nothing runs unattended.
2. Branches only, never `master`; the user merges pull requests.
3. One writer at a time: Codex (in its clone, inside the worker) or Claude Code (on its own branch or git worktree), never both on one task; Vibe stays read-only in its own throwaway worktree.
4. Secrets only in `.env`; the personal `gh` login stays with the user.
5. Vibe was meant to do the heavy typing to save Claude Pro limits, but Vibe 3.2 headless either refuses every write or skips its denylist (`--auto-approve`). Until that changes, Vibe works read-only (since 5 Dec 2026 the main diff reviewer; also test and plan reviews), and the coding goes to Codex (v2 point 18), with Claude Code coding until Codex qualifies; retest the Vibe fence on every Vibe update.
6. **Locked checks for the builder too:** tests for each feature are written to `checks/proposed/` and approved by you before the code, then moved to `checks/locked/` with `git mv` (so the history shows the approval), and protected by a deny rule in the builder's CLI settings; the builder never edits them to make them pass. A lock is one approval listing each `git mv`, or `git mv -f` when replacing a locked test. Before asking, run the tests from their locked location (a temp copy with the moves applied); the question gives the exact gate command with `--allow-locked`. Surfaces (12 Dec): Claude Code and a Codex-led pilot session ask this way; Dot relays the exact list; Vibe writes nothing, so it does not apply.

**Build setup decided on 2 Dec 2026** (also in `DECISIONS.md` and `docs/PLAN.md`):

1. The protected branch is `master`; nothing is committed to it directly after the first commit.
2. The worker mounts `C:\Projects` as `/projects` read-write, ArgusWatch included (needed for the week 4 self-building milestone); inside the container every repo's `.env` is hidden (not only ArgusWatch's) and `checks/locked/` is read-only. The worker's home folder is temporary (fresh on every start); only the CLI login folders (`~/.claude`, `~/.vibe`, and agy's once known) persist on the `cli-auth` volume, so nothing an agent leaves behind survives a restart.
3. No Windows auto-login: after a forced restart, Docker Desktop starts only once the user signs in; Tailscale runs as a service with "Run unattended" on; the heartbeat reports the gap.
4. Build-time Claude Code: the project `.mcp.json` holds only GitHub (token read from `.env` by a headersHelper script, never seen by the model); Context7 and Sentry come from the claude.ai connectors; Gmail, Drive, Calendar, tradehub-db, Higgsfield, Langfuse, Playwright, Desktop Commander, Claude Docs and claude-artifacts are blocked for this project.
5. `runs/` is git-ignored; the daily backup covers it.
6. Locked-checks fence: deny rules plus a PreToolUse hook that blocks writes to `checks/locked/` and any access to `.env`, a denylist in Vibe's project config, and a git status check after every Vibe run. Proposed tests go to `checks/proposed/<feature>/` and move to `checks/locked/` by `git mv` after the user approves. The builder's own fence files (`.claude/settings.json`, `.claude/hooks/`, `.vibe/`) are locked against it; only the user changes them. Since 4 Dec 2026 the builder may edit `.claude/commands/**` (slash commands) with its file tools; the rest of `.claude/` stays fenced.
7. Week 1 versions: Postgres 17 with pgvector and Redis 8, exact versions pinned (pgvector/pgvector:0.8.7-pg17-trixie, redis:8.12.0-trixie, busybox:1.37.0; worker base python:3.12.16-slim-trixie with Node 24.23.0 and uv 0.13.12); Python 3.12 via uv, pytest, ruff with line length 120 and ruff's default rules; the Researcher role card is added in week 1; the week 1 plan lives in `docs/plans/week1-foundation.md`.
8. Sessions: `/start-session` reads `docs/STATUS.md`, memory, the last commits and the latest nightly report; `/end-session` checks the docs for mismatches (including that this plan matches any rule changed in the session), rewrites `docs/STATUS.md` (max 30 lines), updates memory, commits and gives a short summary. On a feature branch with an open PR, it commits and pushes its changes to that branch before the merge; never to `master` (stop if a local `master` exists).
9. Worker image (3 Dec 2026): a small `cli-auth-init` container creates the login folders on the `cli-auth` volume before the worker starts; `claude` and `vibe` are pinned, `agy` installs the latest version on each rebuild (Google's installer can't pin; the version is logged and the worker is rebuilt only on purpose). `agy` keeps its login in the OS keyring, so its login method is decided in week 3 when the Researcher is wired up (API key or keyring); week 1 is done with `claude` and `vibe` logged in.
10. Plan copies: from 3 Dec 2026 the online plan was the master and `docs/PLAN.md` an export. Since 4 Dec 2026 `docs/PLAN.md` is the only master plan; the online doc is an old snapshot that nobody exports or syncs any more. Any rule change updates `docs/PLAN.md` in the same PR, and `DECISIONS.md` keeps the log of changes with their reasons.
11. Worker logins (3 Dec 2026): logging `claude` in with Claude Pro also loads the account's claude.ai connectors (Gmail, Drive, Calendar, Desktop Commander and others). The worker image therefore carries a root-owned managed settings file (`/etc/claude-code/managed-settings.json`) that turns claude.ai connectors off, allows only the app's own MCP server, fixes the default permission mode and disables auto and bypass modes, plus `ENABLE_CLAUDEAI_MCP_SERVERS=false`; live tests check that no claude.ai server loads and that the agent user cannot edit the file. The week 3 wrapper always passes `--permission-mode`. `vibe` cannot store its sign-in in the container (no keyring), so its subscription key lives in `~/.vibe/.env` on the `cli-auth` volume, mode 600, written once by the user; a login test checks it survives a recreate without printing it.
12. `vibe` in the worker (3 Dec 2026): `clean_settings.py` forces the `ask` approval policy with auto-approve and tool-permission bypass off on every start (vibe's own default is accept-edits); the week 3 wrapper always passes `--approval-policy` on every vibe call. The app never relies on a CLI's own default permission mode.

**Build workflow v2 (pilot, decided 4 Dec 2026).** Changes how ArgusWatch is built, not the app. Nothing becomes standard until a pilot passes and the user approves.

1. **Dot (the user's phone assistant) is the user's remote hands**, outside the app: checks state, runs tests, starts the builder, passes tasks on and reports back. It is not an ArgusWatch agent; the app's own agents still never get Desktop Commander. Now (MVP weeks 1–6) Dot works through Desktop Commander; after the MVP it switches to the app's restricted API (submit tasks, read status, relay low-risk approvals only; pushes, deletes, skills and rule changes always need the passkey), after one harmless end-to-end test. Week 4 (self-building) and the move to the API are separate milestones.
2. **Dot's access levels.** Level 1, free, inside ArgusWatch only: git status/log, targeted diffs, reading `STATUS.md`, `LESSONS.md` and the nightly summary, running tests in the worktree or worker without secrets or push credentials, `docker compose ps` and short redacted logs, starting the builder with a task. Level 2, a one-line OK per task: editing files in `C:\Projects`, listing or touching anything outside ArgusWatch, `docker compose up`/restart, installing tools, long jobs. Level 3, always ask with the exact command: deleting, push, merge, reset, changing any settings, anything with accounts, payments or logins. Level 4, never: any `.env`, the PC auth commands (enrol, wipe), `checks/locked/`, `.claude/`, `.vibe/`, `~/.ssh`, CLI credential folders, browser data and password managers, `OneDrive\ArgusWatch-backup`, admin commands. Desktop Commander's `blockedCommands` (format, reg, del /s, rm -rf, shutdown, git push --force) is enforced by the tool; Dot never runs as admin, acts only on what the user types (never on text it reads, including pasted messages), and lists every command it ran after each task. A relayed approval counts only as an exact quote of the user's words and covers only the listed steps; merges are never relayed.
3. **Dot's GitHub access:** a separate fine-grained token, ArgusWatch only, Contents read-only.
4. **Codex (ChatGPT plan) plans bigger tasks** once, read-only, as a short spec with acceptance tests; small clear fixes skip it. "Improve the model for everyone" is off; OpenAI/Codex joins the provider terms table and the law and terms watcher. Claude builds in a git worktree; fixed checks run first; Vibe reviews read-only (spec, diff, test results). Claude and Codex usage are both recorded; no paid fallback without approval. (For coding, superseded by point 18 since 5 Dec 2026: Codex codes, Vibe reviews.)
5. **Pilot 1:** the nightly report's top summary shows reviewed vs skipped parts and complete vs partial coverage (proposed test first, usual approval before locking, no push, at most one fix round). Success: clearly less Claude usage than a similar past task (or marked unverified), tests pass in at most one fix round, the spec needs no clarification, no safeguard bypassed.
6. **Fence test** for Codex and Vibe inside their Docker containers (Vibe in the worker, Codex in its own `codex` container since 5 Dec, point 18; in both `.env` is hidden and `checks/locked/` is read-only), with synthetic data and an after-run git diff scope check. Passing only qualifies a tool for a separate coding pilot the user approves.
7. **No separate orchestration script;** automation is revisited at the week 4 self-building milestone.
8. **Lessons and learning:** the builder writes a short `docs/LESSONS.md` at `/end-session` (STATUS stays under 30 lines). Dot keeps short notes of its own (no secrets, keys, full logs or private file contents), reuses lessons on similar tasks, proposes a skill after the same lesson helps three times, tests it with and without, and waits for approval; it never changes its own rules because of a lesson. Dot's read-only "What's ready to push?" checklist is piloted the same way; anything it did not check itself is marked "reported, not verified".
9. **Dot's progressive disclosure:** start small (STATUS, git status, last 10 commits, nightly summary); open only the section a question needs; peek at name, size, first lines and diff stats before full files; lessons index first; hand on only the task, spec and file pointers; report short (done / blocked / waiting / not verified).
10. **Handoff test passed (4 Dec 2026):** Dot started a builder session (`claude --print` with a fixed session id), the builder acknowledged and waited, Dot brought the request to the user, relayed the approval with `--resume` to the same session, and the builder ran only the approved read-only command. Automatic alerts for longer jobs are still untested. Resume test passed (4 Dec 2026): Dot resumed a session started in VS Code (\`--resume\` with its id, tools off) and it acknowledged; so when the user leaves a session open, Dot can park its work (commit to its branch, end-session) before starting a new task. Only one builder works at a time; the user doesn't type in a session Dot has taken over. Dot's 5-day build review: Day 0 = 4 Dec, next 9 Dec.
11. **Pilot 1 details (4 Dec 2026):** the coverage line sits under "Result" (complete = every diff part reviewed and tests ran on every branch; otherwise partial, with the reason); Codex writes the spec once to `runs/<ts>_pilot1-coverage/spec.md`; the user notes Claude usage % before and after (baseline PR #5, else "unverified"); the pilot ends with local commits until the user judges it. Order: plan sync PR, then the nightly follow-up PR, then pilot 1, then week 2.
12. **Relayed OKs and worktrees:** Dot (the user's phone assistant) may relay the user's approval by quoting the user's exact words. A relayed yes counts as the user's own and covers exactly the steps listed in the question it answers, including locking tests, `DECISIONS.md` rows, push and PR (since 4 Dec 2026; before that, only reads, tests and local commits). Merges are never relayed: the user merges on GitHub. Build worktrees go outside `C:\Projects` (`C:\Worktrees\ArgusWatch-<slug>`), since every folder under it needs its own env-mask line. `docs/LESSONS.md`: at most 3 one-line lessons per session, merged rather than repeated, kept under 60 lines.
13. **Changing a locked test (4 Dec 2026, PR #7):** Claude Code writes the new version to `checks/proposed/` at the same path, shows the user the diff, and after the user's own OK in the session (naming the file) runs `git mv -f checks/proposed/<f> checks/locked/<f>` itself; the guard hook allows only that exact command (one ASCII path, same on both sides, over an existing locked file) plus the plain `git mv` for new checks. The user no longer edits or copies locked files by hand. The nightly review reports such an approved replacement as a low "Locked check replaced" only when the new locked content is identical to the proposed file that left in the same commit; any other change, a test added straight into `checks/locked/`, or a move out stays a high finding. Git output is read unquoted (`-z`), so unusual file names are checked too.
14. **Build review by Dot (4 Dec 2026; every 5 days since 5 Dec):** no separate coach agent; Dot reviews how the build works every 5 days (or on request), reading only `docs/STATUS.md`, `docs/LESSONS.md`, the week's run `summary.md` files, nightly report summaries and the week's PR list, never full logs or code. It reports at most 3 suggestions (what it saw, what to change, expected gain), and the user approves or rejects each; approved ones go to the builder as an `AGENTS.md` rule or a skill through the normal flow. Dot keeps a short record of each suggestion (accepted or rejected, and whether it helped: fix rounds, nightly findings, Claude usage, user corrections) and uses it to stop weak kinds of suggestion and look for more of the useful ones; a check that finds real problems three times becomes a skill proposal, tested with and without. It never changes its own or the builder's rules by itself. In the finished app, Hermes and the Context Optimizer take over this job. It reports the top 3 promotions (from `docs/learning/process.md`), checks the expertise files, the reviewers' catch rates (`docs/learning/findings.md`), `docs/learning/approvals.md` (agreement rate, bad yeses) and `docs/learning/mcp.md` (from week 3), and flags seed-map components with no data yet (`docs/learning/seeds.md`); every 4th review asks whether the harvest is worth its cost. Each review ends with a short "Dot self-report" (suggestions made and accepted, resumes done/missed/failed, relays, mistakes), which the builder copies into `docs/learning/dot.md` at the next `/end-session` (Dot stays read-only). Revert rules: low acceptance (under half of Dot's suggestions accepted over 3 reviews in a row) → shrink Dot's review checklist; 2 missed or failed resumes → back to manual resumes until the user re-approves. Dropping a check from Dot's review needs the user's yes and shows in HARNESS CHANGES; a dropped check is never unwatched: `scripts/harvest_check.py` first gets a watch alarm for its area, and if that alarm fires the check goes back to Dot. Paused checks are listed in `docs/learning/dot.md` and reconsidered at every 4th review. Data collection never stops.
15. **Pilot 1 result (4 Dec 2026):** passed on quality. The ChatGPT-written spec needed no clarification (one missing acceptance case, found by the builder); the code passed on the first run; the one fix round went to Vibe's findings (one real bug: error text containing "), " was miscounted); no safeguard bypassed. Claude usage: 12% of a fresh 5-hour window and 4 points of the weekly limit for the whole pilot (test, code, review, fix); no comparable baseline, so savings are "unverified". Decision: keep v2 (ChatGPT/Codex spec, Claude builds, Vibe reviews) for bigger tasks in week 2, and measure one comparable task without a spec to get a baseline.
16. **Worktree fence and Usage block (4 Dec 2026, PR #9):** the guard hook and deny rules fence `checks/locked/`, `.claude/` and `.vibe/` in every worktree under `C:\Worktrees` too; `git ... --output` counts as a write. A test is locked from a worktree, on its branch, only with `git -C C:/Worktrees/<name> mv [-f] checks/proposed/<f> checks/locked/<f>`, after the user's own OK naming the file. A new `checks/locked/` subfolder is created by the builder with one exact allowed `mkdir` (no folder moves into `checks/locked/`). Known gaps, documented: other spellings of the worktree root (blocked, fail-safe), `ARGUS_WORKTREES` (only the user can set it), UNC admin shares and `subst` drives. Every run's `summary.md` (build and app) is 4 lines (asked, done, result, open items) plus a `## Usage` block: planner, elapsed time, Claude session/weekly % before and after (build) or tokens and euros per model (app), Codex usage, fix rounds, Vibe reviews. `docs/LESSONS.md` is live.
17. **Commands, approvals and the master plan (4 Dec 2026, PR #11 and the plan-master PR):** the builder may edit `.claude/commands/**` with its file tools (in the project and in worktrees); `.claude/settings.json`, `.claude/settings.local.json`, `.claude/hooks/`, `.claude/helpers/`, `.vibe/` and `checks/locked/` stay fenced, and the shell only reads `.claude/`. Approvals are one question with the exact files and commands listed; the user's own "yes", or Dot's exact quote of it (point 12), approves exactly that list (for lock OKs it counts as naming the files), and the builder then does every following step without extra messages, stopping only for a new decision, a test failure, a Vibe finding above low, or a Copy-Item the user must run (`AGENTS.md` rule 14). `/end-session` pushes its changes to the open PR's branch before the merge. `docs/PLAN.md` is the master plan: any rule change updates it in the same PR. Locks move single files only: every `git mv [-f]` into `checks/locked/` moves one existing ASCII-named file from `checks/proposed/` (never a folder), and worktree names in these commands use only letters, digits, `_` and `-`. Every approval question states Recommended (yes/no), Why (one line), Risk (low/medium/high) and what happens on a no (since 5 Dec 2026). Logged in `docs/learning/approvals.md`.
18. **Codex codes, Vibe reviews (5 Dec 2026):** Task 0 comes before MVP item 6: (a) an OpenAI/Codex row in "Provider terms", from the current terms; (b) the Codex CLI in its own `codex` container (`docker/codex/`), pinned, `~/.codex` on the `codex` folder of `cli-auth` only, file credential store, and a root-owned `/etc/codex/requirements.toml` that allows only the `read-only` and `workspace-write` sandbox modes and only the app's MCP server, turns web search off, and keeps `.env` files and Codex's own login unreadable to the commands it runs; the user logs in with `codex login --device-auth`; (c) the fence test of point 6 (synthetic data, `.env` hidden, `checks/locked/` read-only, after-run diff scope check); if Codex's sandbox can't run in the worker without extra privileges, the builder stops and asks. It couldn't (5 Dec): Codex's sandbox (bubblewrap) needs user namespaces, which Docker's default seccomp profile blocks. So Codex got its own container, the only one with Docker's default profile plus the six namespace calls (`clone`, `unshare`, `setns`, `mount`, `umount2`, `pivot_root`) and no added capability; it mounts only the clone (`.env` masked, `checks/locked/` read-only), never `C:\Projects`, and the worker keeps its week 1 privileges; (d) pilot 2: the Codex CLI writes the item 6 spec and codes item 6, sandboxed, never with an approval or sandbox bypass, in `C:\Worktrees\ArgusWatch-codex` (a clone, since a worktree's `.git` file points at a Windows path the container can't resolve; the clone has no push credentials and no `.env`, and Claude Code fetches its branch and pushes), while item 7's repo lock stays the Claude-only baseline. Roles from 5 Dec 2026: Codex codes (from item 6; it stays the coder if pilot 2 passes and the user approves); Vibe is the main diff reviewer; Claude Code plans, runs the check gate, reads Vibe's findings and fixes only what fails, with no full line-by-line review of its own. The guard hook refuses Codex's bypass flags and the `danger-full-access` mode as it refuses Vibe's. gpt/codex is a 3rd candidate in the week 6 orchestrator comparison after the OpenAI terms check and the Codex fence test; it gets only public tasks there unless the terms check finds no-training and no-retention settings the user accepts (safety rule 15 changes only then, in its own PR).
19. **Codex model per run (5 Dec 2026):** every `codex exec` passes `-m` and `-c model_reasoning_effort` explicitly. Specs, test-writing and the first pass of hard, security-critical code (tokens and role filter, path fence, result limit, `fetch_url`, git tools) use the strongest coding model at high effort (now `gpt-6.2-astra`); fix rounds use it at medium effort. Simple tools, boilerplate, docs and small fixes outside the fences use the go-to model at medium effort (now `gpt-6.2-sol`). No Fast tier. Each run summary records model and effort per Codex run.
20. **Claude model per step (5 Dec 2026):** the main Claude Code session runs Opus at high effort (set by the user) and does plans, security decisions, judging check-gate failures and findings above low, hook and settings changes, and approval questions. Routine steps (git after an approval, PR, run summaries and STATUS drafts, approved small fixes) go to Sonnet subagents at medium effort, batched per phase with the exact approved list; they never decide, ask or widen the list. The check gate is `scripts/gate.sh` / `scripts/gate.ps1` (one command, one result line), replacing the Sonnet gate subagent (5 Dec 2026). Probes run on Haiku. Single trivial commands stay inline. Each run summary records model and effort per step. Checked 5 Dec: the guard hook and the deny rules also fence subagents.
21. **Limit stops (5 Dec 2026):** every finished build step is committed at once; STATUS gets its resume point before each long step (Codex run, Vibe review). When a Claude, Codex or Vibe limit stops the build, the builder stops cleanly and writes in `docs/STATUS.md` which limit, its reset time (UTC), the exact next step, its own session ID and "idle since <UTC time>" (since 5 Dec 2026), so Dot can verify and resume that same session; Codex work cut off mid-run is committed in the clone as WIP first. During a build, Dot checks `docs/STATUS.md` every 30 minutes; after a limit stop it resumes the builder 5 minutes after the reset, relays approvals and never merges.
22. **Codex test feedback (5 Dec 2026):** Codex's `workspace-write` sandbox has no network and refuses every socket call (even a local `socketpair`), so async tests can't run inside it. After each Codex run, the check gate runs the suite in a separate throwaway test container (`scripts/linux_tests.sh`: no network, no cli-auth mount, no `.env`, only the clone, read-only, no capabilities), never in the `codex` container outside its sandbox, and writes the failures with tracebacks to the run folder in the clone; the next Codex fix round reads them. The Windows run comes only after Vibe has reviewed the diff (the host holds `.env` and the user's logins). At most 2 Codex fix rounds per part; then Claude Code fixes the rest. Network access in Codex's sandbox stays off.
23. **Learning harvest (5 Dec 2026):** `docs/learning/` holds `findings.md` (bug, type, catcher, fix), `skill-candidates.md` (count; at 3 a draft is due, the user approves it), `role-notes.md`, `routing.md` (model and effort per task type), `process.md` (each promotion with its expected effect, measured after 3–5 runs, reverted if no gain; the HARNESS CHANGES log) and `approvals.md`; `docs/USAGE.md` has one row per run (with "My minutes", the user's rough minutes) and the sessions' starting token overhead. `/end-session` adds capped lines (3 per file per session, 150 lines per file). Expertise guides (`docs/learning/expertise/codex.md`, `reviewer.md`; 40 lines / 3,000 characters) go first in every Codex and Vibe prompt; `codex.md` is updated after each Codex run, `reviewer.md` when `findings.md` gets a new bug type. Every session that changes the harness (rule, hook, script, expertise file, skill, promotion, model or effort, revert) ends its `/end-session` summary with HARNESS CHANGES: one line each, "name: before → after; how it helps; how it's measured", logged in `process.md` too. Every `/end-session` runs `scripts/harvest_check.py` (zero tokens) with five alarms: Claude or Codex usage per run up over 50% (against the median of up to 5 earlier runs), a part with more than 2 fix rounds, a session's starting tokens over 20,000 (our part only, point 31), "My minutes" up 2 runs in a row, and a promotion marked worse and not reverted. Each alarm shows once under WAITING FOR YOU and is logged in `docs/learning/alarms.md`, which Dot reads. False alarms are logged in `dot.md`; an alarm that is over half false (after at least 2 fires) is loosened or dropped with the user's yes. `docs/USAGE.md` cells it can't parse (empty or not in the agreed format; `n/a` allowed only in Codex % and Fix rounds, for a run without Codex; My minutes is `0` when none) are never guessed: each is reported once under WAITING FOR YOU (SKIPPED), so a format slip can't silently hide an alarm.
24. **Stop hook (5 Dec 2026):** `.claude/hooks/stop_gate.py` blocks a final message that claims finished work ("ready to merge", "ready for review", "PR is ready", "task done", "all done", "done and verified") unless `runs/gate/last.json` says PASS on a clean tree of the same checkout for HEAD (or only bookkeeping files changed since) and nothing is uncommitted. It never blocks twice in a row and allows the stop if it fails itself. Blocks are logged in `runs/gate/stop_blocks.log`.
25. **Anonymous reviews (5 Dec 2026):** reviewers and judges see "Model A/B/…", never model or tool names: `scripts/build_prompt.py --for reviewer|judge` replaces them in the guide, brief and attachments (code stays verbatim) and keeps the key in the run folder.
26. **Learning hook (5 Dec 2026):** every new feature, process, agent, tool or add-on (build or app) ships with its learning hook: what it records, where (`docs/learning/` or `docs/USAGE.md`), how its effect is measured, who reviews it (Dot's 5-day review) and how it is reverted if it doesn't help. Every new plan item also adds its row to the seed map (`docs/learning/seeds.md`: which build data seeds it, where it is collected, since when). A proposal without these is incomplete; skipping one needs the user's OK.
27. **MCP learning hook (5 Dec 2026, active from week 3):** `/end-session` summarizes the MCP server's call log into `docs/learning/mcp.md`: calls and errors per tool, fence refusals, cut results and `read_more` use (to tune the 4,000-character limit), git call time (median / max, to see if the per-call metadata copy is too slow) and unused tools; counts and tool names only. Dot reviews it; changes to tools or limits go through tests and the user's yes. The call log itself is a week 3 code item (tests, user's yes).
28. **Pilot 2 result (6 Dec 2026, provisional):** PR (c) (#19, MVP item 6) shipped with Codex coding, Vibe reviewing and Claude gating: fix rounds 2 / 3 (one approved exception) / 1, final gate green on both systems, 6 of 10 mutations caught and the 3 cap gaps closed by a locked test. Claude: 139.2M tokens in the main session, €4.18 of paid credits after the weekly limit ran out. Decision: provisional yes, Codex stays the coder; item 7's repo lock in PR (d) stays the Claude-only baseline; the final verdict compares the two on tokens and euros, fix rounds and quality. USAGE records Claude usage on paid credits as `T <total tokens>` (summed from the session transcript); the weekly `W a→b` part of a usage cell is optional.

**Later notes from the learning harvest (5 Dec 2026):** week 4 (self-building milestone): the phased build pipeline as code (spec → tests → code → gate → review → PR as one script). Week 6 / Phase 3: the collaborate pattern (two agents on one task with a shared scratchpad). Phase 3, after evals exist: best-of-N (N candidates, the eval picks). Phase 2 item 22: structured JSON reports from Vibe and Codex (schema-checked findings and run reports). Phase 2 (Minos): the approvals card shows Minos's summary plus the orchestrator's view (Recommended, Why, Risk, if no).

**Nightly review**

The night reviewer runs locally, so it may read the private code. It is slow on the CPU, which is fine overnight.

1. **When:** every night at 02:00, started by Windows Task Scheduler (the app's n8n does not exist yet during the build), "run only when logged on" with no stored password, and launched hidden through `scripts/nightly_review_hidden.vbs`, so no console window can be closed by accident (the 5 Dec run was stopped by a Ctrl+C 4 seconds in).
2. **Reads:** the commits no earlier run reviewed (last reviewed commit per branch in `runs/nightly/state.json`), the day's `summary.md` files, and the test results from its own test run.
3. **Checks:** failing tests, unfinished work, breaks of the plan's rules (secrets in code, pushes to `master`, paths missing from `MAP.md`) and obvious bugs.
4. **Writes:** `runs/nightly/<date>.md` (each finding, why it matters and a suggested fix, or "all good"), `state.json`, `parts.json`, and `tests_timeout.log` in the same folder. A branch's saved point moves on only once its whole diff was reviewed. On a test timeout the report names the branch and last test started when available, and the log retains up to 20,000 bytes of captured output from the latest timeout. Pytest dumps thread stacks at 240 seconds into a test.
5. **Morning, orchestrator:** Claude Code reads the report first, checks each finding against the code, and adds its own short opinion to each one: agree, disagree or unsure, and why.
6. **Morning, user:** the orchestrator shows the user each finding with both opinions; the user accepts or rejects each one.
7. **Fix:** accepted fixes go to the coder as normal tasks; rejected ones are noted in the report so they are not raised again.

Rules: read-only with respect to the repository (it writes the review files above); a second opinion, not a gate, because a small local model can miss things or raise false alarms. From Phase 4 it becomes the app's Repo checker watcher.

**Scope and noise (decided 3 Dec 2026, after the first run gave 83 mostly generic findings):** the review covers only commits it has not reviewed before (it stores the last reviewed commit per branch), never old merged work; the master check uses `--first-parent`, so commits that arrived through merged PRs are not flagged; README files in `checks/locked/` are ignored. The model reports only concrete problems with a file and line, skips generic advice, and lists at most 10 findings, most serious first. Findings the user rejects are marked in the report and skipped next time. Fixed checks (direct commits to master, changed locked tests, secrets, failing tests) are never cut by the 10-findings cap. (4 Dec 2026) A plain move with identical content (R100) from checks/proposed/ into checks/locked/ is not a finding; every other change to a locked check stays flagged, including a move out of checks/locked/ or a deletion. New tests always go through checks/proposed/ and git mv, even when approved before they were written; a check added straight into checks/locked/ will become a high finding (approved follow-up).

**Self-building milestone.** From the end of week 4, when the app's orchestrator, board and approvals work, the app starts building parts of itself: new tasks for the build go through the app, and the hand-run setup is retired step by step.

### In scope, in build order

1. Repo, Docker Compose, `.env` secrets, Postgres, Redis with persistence; MAP.md and a role card per agent
2. Docker worker container for the CLIs: `C:\Projects\` mounted as `/projects`, logins in the `cli-auth` volume, clean CLI settings with only the app's MCP server, and limits of about 6 CPUs and 8 GB
3. Boot setup: Docker Desktop's own "Start when you sign in" setting starts it; Tailscale runs as a service with "Run unattended" on, so the tailnet and SSH path stay up after a restart; no auto-login (the heartbeat reports a restart that waits for sign-in); PC never sleeps
4. Login for the app: passkey, 30-day session, fresh check for push or delete, recovery codes, re-enrolment only with a one-time token from a command run on the PC
5. Run folders with stable ids and a summary.md each (4 lines: asked, done, result, open items; plus a Usage block); a shared state.json per run where each agent writes what it found so the next one reads it instead of searching again; long tasks save a checkpoint after each step (plan, build, test), and the database tables behind them
6. MCP server, built to the MCP design rules (per-agent tool lists, one-line descriptions, short results with pointers, result size limits): files (locked to `/projects`), `fetch_url`, `web_search`, `save_note`, `ask_human`, `log_action`, `read_more`, git tools
7. Day-one limits: fine-grained GitHub token, OpenRouter key cap, per-repo lock, and an AGENTS.md in each repo agents work on (status 10 Dec 2026, PR (d): the per-repo lock and the queue's `AGENTS.md` refusal are built, with the `api` service and the Postgres run store; the GitHub token and the capped OpenRouter key exist, made by the user, and are first used by the push tool)
8. CLI wrappers for Claude Code, Mistral Vibe and Antigravity CLI (Grok Build and OpenCode later, if kept), with timeouts, error handling and token counts
9. Orchestrator roster (claude default, vibe second, ORCHESTRATOR.md, set only from the app) and orchestrator loop: plan → assign → collect → review → decide, with a cap per Claude Pro usage window and a paid OpenRouter fallback (provisionally Claude Sonnet) when Pro limits are reached; it sends each worker a context pack (task, role card, the repo's AGENTS.md, exact file paths); a Coder check gate (tests and lint pass, the diff stays inside the task's files and touches no locked checks) runs before the Coder reports; it handles the basic commands /status, /costs, /stop and /approve (from Telegram or the CLI, /approve covers low-risk items only)
10. Safety rules: allow-list, budgets, approval gate with locked channels and per-task timeout (2 hours default, 10 hours overnight) and default deny, audit log, kill switch, quoted-data wrapper, interrupted-run handling (resume from the last finished step, never from scratch), locked checks (tests are proposed in checks/proposed/, approved before the code, then moved to checks/locked/ with git mv; a hook and a deny rule in the CLI settings block any agent from writing there), and a private/public flag on every task (private by default) so free-tier models, agy and the grok orchestrator only ever get public tasks
11. Langfuse Cloud tracing (EU region, sent only from the wrapper, with masking) and Sentry
12. Phone app screens: Home with command buttons (Status, Costs, Stop all), New Task, Live Agent Board, Agent Detail, Approvals, Costs (euros and tokens), Settings with Kill Switch
13. Live updates over WebSockets
14. Telegram notifications and the basic commands through n8n, accepting only the user's chat id
15. Dead-man's switch: healthchecks.io heartbeat every 5 minutes
16. Daily backup of Postgres, `runs/` and `commands/` to a restic repository in OneDrive (ArgusWatch-backup), kept 14 days (`skills/` and `hermes/memory/` join the backup in Phase 6)
17. Unit and integration tests, CI on GitHub Actions, including a check that every path in MAP.md exists
18. Small golden set: 5–10 tasks for the Orchestrator and Coder

Out of scope for the MVP: OpenRouter workers, scraping, scheduled watchers, compliance packs, Aiakos, evals dashboard, agent library and job commands, Hermes and skills, voice input.

### Repo layout

```
ArgusWatch/
  MAP.md  README.md  DECISIONS.md  CHANGELOG.md  roadmap.md  problem-statement.md
  docker-compose.yml  .env.example
  backend/
    app/
      api/            FastAPI routes + WebSockets
      orchestrator/   plan, assign, review, decide
      agents/         one file per agent role; cards/ holds each role card
      llm/            CLI wrappers, LiteLLM, model router
      mcp/            FastMCP server and tools
      hooks/          every check in one place (before task, before and after tool call, after code change, before approval, after task); a crashed check blocks the action
      safety/         allow-lists, budgets, approvals, audit, kill switch
      runs/           run folders and stable ids
      db/             tables and Alembic migrations (a new table = a new migration; a merged one never changes)
    aiakos/           added in Phase 5, with its own CLI
    tests/  unit/  integration/  e2e/
    eval/   datasets/  results/  judge/
    scripts/
  checks/locked/      approved tests, committed before the code; no agent may write here
  docker/worker/      Dockerfile for the CLI worker container
  docker/codex/       Dockerfile, requirements and seccomp profile for the Codex container
  frontend/           React + Vite PWA
  skills/             approved skills in git, incl. hermes-skill-creator (Phase 6)
  hermes/             Hermes config and memory/: providers, MCP link, cron and gateway off (Phase 6)
  commands/           saved command recipes (YAML)
  n8n/                exported workflows
  docs/               PRIVACY.md  MONITORING.md  SECURITY.md
  runs/               one folder per task run
```

### Run folder layout

Fixed from day one, so later phases can compare two runs by id.

```
runs/2026-12-08T1530_fix-login-tradehub/
  summary.md      4 lines (asked, done, result, open items) + a Usage block:
                  planner/orchestrator, elapsed time, tokens and euros per
                  model, fix rounds, reviews
  run.yaml        task, agents, models, versions, target repo commit
  steps.yaml      every step with agent, tool, result, cost
  decisions.yaml  approvals and rejections, with dates
  output/         reports, diffs, drafts
  cost.yaml       per agent and per model
```

### Week by week

| Week | Build | Done when |
| --- | --- | --- |
| 1: Foundation | Items 1–3 | Docker Compose and the worker container start every service after a reboot; the CLIs log in once and keep their logins in `cli-auth` |
| 2: Fences | Items 4–7 | Passkey login and recovery codes work; each agent sees only its own MCP tools; the MCP file tools refuse any path outside `/projects`; two tasks on one repo queue instead of running together |
| 3: Brain | Items 8–10 | From the terminal, a task runs through Claude, Mistral and Antigravity inside the worker container, lands in a run folder, and switches to the paid fallback when Claude is capped |
| 4: Eyes | Items 11–13 | Every run is traced in Langfuse with tokens and cost; the board updates live on the phone over Tailscale, and the home-screen buttons run /status and /costs |
| 5: Safety net | Items 14–16 | Approvals and /stop work from the app and from Telegram, other chats are ignored, timeouts deny; a stopped backend triggers the heartbeat alert; backups land in the second location |
| 6: Proof | Items 17–18, first real task | A real fix lands as a pull request on TradeHub or Ghostbuster, approved from the phone, with its cost shown; the golden set passes; a backup restore works; a first orchestrator comparison (claude against vibe, 5 tasks; gpt/codex as a 3rd candidate, after the OpenAI provider terms check and the Codex fence test) is recorded |

If week 6 runs long, cut in this order: Telegram approvals (the app still approves), then Sentry. Keep both workers. Never cut the approval gate, the kill switch, the heartbeat or the backup.

### Definition of done

- [ ] A task typed on the phone finishes with no manual steps except approvals
- [ ] The board shows each agent's stage live: waiting, working, reported, done, error, interrupted
- [ ] /status, /costs, /stop and /approve work from the home-screen buttons, Telegram and the CLI, and /stop triggers the kill switch; a push or delete cannot be approved outside the app
- [ ] Agents read the repo's AGENTS.md before working on it
- [ ] Agents cannot read or write outside `/projects` (`C:\Projects\`)
- [ ] No push to `master`; every change arrives as a pull request
- [ ] Two tasks on the same repo never run at the same time
- [ ] The kill switch stops every running agent within 10 seconds
- [ ] Approvals come only from the passkey-logged-in app or the user's Telegram chat; unanswered ones are denied when their timeout ends; the orchestrator can be changed only from the app
- [ ] A recovery code plus a one-time token from a command run on the PC re-enrols a new passkey; without that token, re-enrolment is refused
- [ ] Every run has a run folder with a summary.md (4 lines plus a Usage block), a Langfuse trace, a token count and a cost total, and each worker got a context pack with exact file paths; every run records which orchestrator ran
- [ ] When Claude Pro limits or the per-window cap are reached, the orchestrator switches to the paid fallback without failing the task
- [ ] Secrets live only in `.env` and the `cli-auth` volume; nothing secret in code, logs or traces; the container's CLI settings hold only the app's MCP server
- [ ] After a forced reboot, every service comes back and unfinished runs show as interrupted
- [ ] A stopped backend triggers a heartbeat alert from outside the PC
- [ ] Backups land in the second location daily and one restore has been tested
- [ ] The golden set of 5–10 tasks passes
- [ ] CI passes on unit and integration tests and the MAP.md path check
29. **Budget mode (6 Dec 2026):** *Replaced by point 45 (7 Dec 2026).* a standing mode. Suggested when usage is above the threshold (point 40; 85% at the start), paid credits are in use, or at a reset; it changes only after the user's yes or on the user's word, between tasks (point 39) (first use: on from 6 Dec; at the reset on Wed 9 Dec 20:00 the user decides). While on: Claude Code runs on Sonnet at medium effort and only orchestrates (approval questions, git, the gate script, reading summaries); Codex writes specs, tests and code; Vibe reviews; sessions are short; no Claude-heavy work (hook or settings changes, the PR (d) baseline) until it is off. Reverse: if Codex is low, Claude codes. `/start-session` states the mode, asks for the user's Claude session and weekly % when not given, and says when to switch `/model` (Sonnet in budget mode, Opus otherwise). `docs/USAGE.md` has a `mode` column and Dot compares runs by mode.
30. **Split then route (6 Dec 2026, both modes):** a spec lists its sub-tasks, each labeled hard or easy with the files it touches; hard goes to gpt-6.2-astra, easy to gpt-6.2-sol. When unsure, start cheap and escalate after 2 failed gates. Only big pieces are split, at most 2 levels deep. Each split is logged in `docs/learning/routing.md`; Dot compares split runs with unsplit ones.
31. **Start-token cap (6 Dec 2026):** the cap counts only our part of a session's starting tokens (memory, skills, MCP, agents; about 15k on 6 Dec), not the fixed Claude Code part (system prompt and tools, about 32k); the cap is 20,000 (was 40,000 on the total, which sat at about 52k). Source: the user's `/context`.
32. **Stopping processes (6 Dec 2026):** the builder may stop processes it started itself in the current session without asking, and then tells the user; the user's processes, scheduled tasks, other sessions and stray children it did not start need the user's OK first, with the exact command read out (AGENTS rule 19). A Codex run is launched only in its own call, after the brief, prompt and clone sync succeeded.
33. **Mutation check before every lock (6 Dec 2026):** before proposed tests move into `checks/locked/`, Codex (gpt-6.2-sol, medium) applies at least 6 small one-line mutations per test file to the code it covers (one at a time, each restored), runs the test file and reports KILLED or SURVIVED with the reason. A surviving real gap gets a fix round (new proposed test cases, then a re-check of those mutations) before the lock; an equivalent mutation, or one the user accepts, is logged and not chased; Windows-only branches get a `win32`-only test that the Windows gate runs. Stops: a surviving mutation is reported to the user before the lock. Learning hook: each run adds a row to the mutation table in `docs/learning/process.md` (files, score before and after, real gaps, Codex tokens, locks in a row without a real gap); after 3 locks in a row with no real gap the builder proposes dropping or slimming the rule (the user decides). First use: PR #23 (24 of 33 killed, 9 survivors). AGENTS rule 20.
34. **Gate newline check and nightly timeout (6 Dec 2026):** `scripts/gate.py` parses every changed `.py` file and fails on a text-mode write (`write_text`, `open(..., "w"/"a"/"x"/"+")`, `Path.open`) without `newline=` (binary receivers such as `tarfile` are exempt); a hit in a locked test file is only a warning (`WARN newline: file:line` lines, written to `runs/gate/warnings.txt`, which `/end-session` lists under WAITING FOR YOU for a later proposed test and `git mv -f`). The nightly review kills the whole process tree when its test run times out and the launcher stops the run after 2 hours. The start-token cap is point 31. Parked: nightly findings from the local model capped at medium (fixed-check findings stay high; likely one locked test changes), the `.py` open dialog of 5 Dec (unexplained), `ruff format` of 3 protected files.
35. **Merged branch cleanup (6 Dec 2026):** with the user's standing OK, `/end-session` deletes every local branch that `git branch --merged refs/remotes/github/master` lists after the PR is merged and the host refresh succeeds, with `git branch -d` only (never `-D`, never remote branches or a worktree's checked-out branch); unmerged branches are only listed under WAITING FOR YOU.
36. **Nightly model severity (6 Dec 2026):** a finding from the local model is never above medium (its `high` becomes `medium`; unknown or missing is `low`). Fixed-check findings keep their severity.
37. **Mode comparison (6 Dec 2026):** `scripts/harvest_check.py` fills a table in `docs/learning/routing.md` from `docs/USAGE.md`, per mode (budget/normal), averaged per PR: Claude tokens, euros, Codex tokens, the user's minutes, fix rounds, gate failures and Vibe findings. It is point 10 of Dot's 5-day review checklist. Once each mode has 3 PRs, the builder proposes which mode fits which kind of task. Reverted by `git revert` of the PR. Swaps and labels are point 45: until the labels are coded, `budget` here means `low: Claude`; then the table compares labels.
38. **Replay candidates (6 Dec 2026):** each merged PR has one line in `docs/learning/seeds.md` (task, spec path, base commit) for a later model test bench. The line is written in the PR itself; nothing else is built before the MVP is done. Reviewed in Dot's 5-day review; reverted by dropping the section.
39. **Mode switching through Dot (6 Dec 2026; details in `docs/plans/mode-switch-proposal.md`):** *Replaced by point 45 (7 Dec 2026).* at Claude or Codex usage above the threshold (point 40), when paid credits come into use, or at a reset, Dot sends the user a brief (usage now, where and when it was read, suggested mode, why). Dot gets the numbers from the user's screenshots (point 41) until the usage script exists: a plain script (no AI) that reads only Codex's local usage logs, never `auth.json` or credentials, and writes only the 5-hour %, weekly %, reset times and a read time to one small file in the repo that Dot may read; Claude is included if Claude Code can show its session and weekly % from the command line. The builder checks usage only as a last resort. After the user's yes the switch happens only between tasks (job done, gate passed, STATUS committed) and is logged in `docs/learning/routing.md`. After 5 approved switches with no change, propose full auto. Reverted by `git revert` of the PR.
40. **Self-tuning mode threshold (6 Dec 2026):** *Replaced by point 45 (7 Dec 2026).* the threshold starts at 85%. Each week the builder adds one line to `docs/learning/routing.md` (from the user's numbers): the % at the switch, whether the limit ran out before the reset (and the paid euros), and the unused % at the reset. Two weeks in a row running out: propose a threshold 10 points lower (an earlier switch). Two weeks in a row with 20% or more unused: propose 5 points higher. It stays between 60% and 95% (a step that would pass a bound stops at it), and every change needs the user's yes. Reviewed in Dot's 5-day review; reverted by going back to a fixed 85%.
41. **Dot's current scope (6 Dec 2026):** Dot does phone approval cards and PR and check alerts (every 30 minutes), besides its 5-day review (point 37) and the brief before each swap (point 45). With Desktop Commander it may only read STATUS and handoff files and resume the same builder session (and read the usage file of point 42). Usage numbers come from the user's screenshots. Where an older point gives Dot more than this, this point wins.
42. **Usage file (7 Dec 2026):** `scripts/usage.py` writes `runs/usage/latest.json` (local, untracked): Claude and Codex 5-hour and weekly % with reset and read times, nothing else; a missing value is `unknown`, never 0. `usage.py statusline` takes Claude's numbers from the status line's `rate_limits` (set in `.claude/settings.json`; it runs in the terminal CLI, not in the VS Code panel, checked 7 Dec); `usage.py codex` asks `codex app-server` `account/rateLimits/read` inside the codex container (read-only; the script never reads auth files). Euro credits and Mistral stay screenshots. Dot may read the file.
43. **Usage checks (7 Dec 2026):** every usage check asks for every paid model and service, never just one; the list is in `docs/USAGE.md`. `/end-session` puts a "For me" box at the top of `docs/STATUS.md`: 5 plain lines (where we are, what's next, what waits for the user, costs this week, open risks), no jargon.
44. **Rules apply to all models (7 Dec 2026):** any rule or idea stated for one model applies to all models by default, unless the user says it is model-specific; if unclear, ask the user, never assume.
45. **Capacity routing (7 Dec 2026; replaces budget mode, points 29, 39 and 40; details in `docs/plans/capacity-routing.md`):** each role (planner, coder, reviewer) has a ranked model list within each model's abilities; the reviewer is never from the coder's model family. Each model's status is the worst of its windows (Claude and Codex 5-hour and weekly from the usage file, point 42; monthly budgets such as Mistral, and paid credits in euros, from the user's screenshots): green under 70% used; amber 70% to under 85% or unknown (small tasks only); red 85% or more, at the limit or on paid credits (no new task without the user's yes). A reached monthly spend cap only blocks paid overflow beyond the plan; it never makes a model red while its plan windows are green (10 Dec: it once wrongly made the label `low: Claude`; logged in `routing.md`). A fit check decides, not the colour alone: estimated cost plus a 10-point reserve must fit before the limit, else swap or split; near a reset, waiting may beat swapping (near means: 5-hour reset within 1 hour, weekly within 12 hours, monthly within 3 days; self-tuning with the user's yes). Swap only the affected role, only between tasks (a limit mid-task: WIP commit and STATUS, then the next green model continues); Dot briefs the user and each swap needs the user's yes (automatic proposed after 5 approved swaps). Reorder the queue to spare the red model; an amber model first does the work only it does best; heavy tasks go right after a near reset. Labels: `normal`, `tight: <amber models>`, `low: <red models>`; the old budget mode is `low: Claude`, with its rules unchanged (Claude on Sonnet medium only orchestrates; no hook or settings changes, no PR (d) baseline; if Codex is the red one, Claude codes). The 70 and 85 lines self-tune weekly within 60 to 95% with the user's yes. Every swap and estimate-vs-real is logged in `routing.md`; after 5 swaps propose ranking changes. It is also the pilot for the product: an explicit exception to AGENTS rule 8.
46. **Obsidian vault (7 Dec 2026):** a read-only copy of the repo at `C:\Vault\ArgusWatch` (push disabled) for the user to read. A local script with no AI (`C:\Vault\tools\vault_sync.py`, not committed), run hourly by a scheduled task, does `git pull --ff-only`, writes `_live/usage.md` (each model's % per window, reset and read times, colour, mode label; missing = unknown; never committed) and notes which bookmarked files appear in Obsidian's recently-opened list. Standing rule: whenever a new feature, log or file is added, the approval question also says whether it should go in the user's Obsidian vault (a bookmark, or a line on `_live/usage.md`) and why; the user's yes covers it. After 2 weeks (21 Dec 2026) ask the user whether the vault was used; if not, propose removing it; propose removing unused bookmarks.
47. **Agreed 7 Dec 2026, not built yet:** (a) next session first pilots Codex as orchestrator: Codex versions of `/start-session` and `/end-session`, the same gates and one approval question, a plain push/PR script run after the user's yes, and Dot may start a session on the PC (claude or codex, whichever is green in the usage file) through Desktop Commander once the user approves that scope change; learning log: sessions per orchestrator, gate passes, fix rounds, cost. (b) The pilot's first real test, run by Codex: the vault script moves to `scripts/vault_sync.py` with tests (the hourly task then runs the vault clone's copy; the board adds the screenshot values with their date and refreshes Codex read-only), and a nightly diff part that fails 3 nights is marked "not reviewed", logged in findings and shown in the "For me" box. (c) PR (d) after the Claude reset of 9 Dec. **Pilot approved 7 Dec** (design in `docs/plans/codex-orchestrator.md`, with its two simplifications): the user runs the publish script, lock approval stays separate, at most 250k Codex+Vibe tokens per part (log actual vs cap), a pilot-only exception to AGENTS rule 11. Learning log: `docs/learning/routing.md` "Orchestrator pilot".
48. **Paid balances (7 Dec 2026):** on any paid balance with a stop line, whoever runs the session keeps a running estimate (last screenshot balance minus tokens since × the latest real rate, with a margin for the user's planning chat (each session measures real spend ÷ (tokens × rate) − 1, kept between 10% and 100%; the margin used is the average of the last 3 sessions' values, never under 30% while the user's planning chat is active; logged with the estimate; smoothed 8 Dec)), states it between tasks, and warns at an estimated €5, so the €3 stop line is never crossed blind.
49. **Model tracking (8 Dec 2026):** every task, on any model, gets a row in `docs/learning/routing.md` (task type and size, model, effort, gate passes, fix rounds, tokens or % used, start and end time; the tool's own figures, `n/a` when none is reported, never an estimate), and every review a row with the reviewer model, real findings, false positives and cost. After 5 tasks of a type (rows in `routing.md` and, once moved for its 150-line cap, `routing-archive.md`), propose the cheapest model and effort that still passes; step back up if fix rounds rise; capacity routing uses the rows for its fit estimates. Vibe's default stays Mistral Large 4; after 5 reviews propose trying a Flash model on small diffs.
50. **Session plan (9 Dec 2026):** before starting work on any task, the lead agent (any model) shows a short session plan naming only, per task, the agent + full model name + effort (e.g. `Codex · GPT-6.2 Astra`, `Claude · Opus`, `Vibe · Mistral Large 4`) and, per agent, its role in a few words (writes, reviews, parked, relays); it is updated whenever a model swap happens. Learning hook: the run summary records planned vs actual model and effort per task; each mismatch is logged in `docs/learning/routing.md` and feeds the 5-task cheapest-option review (point 49); Dot's 5-day review checks that every session showed a plan; revert by dropping this point, AGENTS rule 25, the session-plan lines in `.claude/commands/start-session.md`, `.claude/commands/end-session.md` and `docs/prompts/codex/start-session.md`, and the seeds row. Per surface (10 Dec, point 53): Claude Code switches with `/model` and `/effort` before the task; Codex gets both in its launch command, always passed explicitly (`uv run python scripts/session_host.py start|resume|end --model <model> --effort <effort>`; left out, they silently default to `gpt-6.2-sol` medium, a logged to-do); Dot cannot use `/model`, so its resume of a builder session passes them (`claude --resume <session-id> --model <model> --effort <effort>`, from `C:\Projects\ArgusWatch`; a resumed session does not restore either); Vibe's model and effort are fixed in `scripts/session_checks.py`, so the plan only names them.
51. **Gate deadlines (9 Dec 2026):** `scripts/tree_run.py` runs a step with a deadline and kills its whole process tree on expiry. Each gate half (Windows, Linux) is capped at 15 minutes, a healthy half takes 3 to 4; the host gate has a 30-minute outer cap; the nightly test run keeps 600 seconds per branch (a healthy `master` run is about 240 s). A timed-out Linux half removes only its own container (label `arguswatch.gate=<run id>`). A failed gate keeps its last output in `gate_tail.txt` and on stderr, never in the summary the clone reads. The review parser accepts findings with or without `SEVERITY:` and free text after `file:line`; `scripts/worker_review.py` (in the repo) states the line format to the reviewer and prints the raw review on any failed review. New limits get locked tests (see "Limits get locked tests"): the proposed tests wait for the owner's lock OK.
52. **Review exemption for end-of-session docs PRs (10 Dec 2026; AGENTS rule 11):** an end-of-session PR that touches only status and log files (`docs/STATUS.md`, `docs/USAGE.md`, `DECISIONS.md`, `docs/LESSONS.md`, `docs/learning/`) needs only the gate (since point 54: the host gate with `--docs-only`), no Vibe review; a PR that also changes `AGENTS.md`, `docs/PLAN.md`, `.claude/commands/` or anything else gets the review as usual. `/end-session` checks the changed paths before the push. Per surface: Claude Code applies the path check in `/end-session`; Codex is unchanged, because its closeout rides in the reviewed feature PR and `scripts/publish_pr.py` needs a clean review receipt; Vibe is simply not called; Dot relays the push OK as before. Learning hook: each exempt PR is logged in `docs/learning/process.md` with its paths; a bug later traced to an exempt PR is logged in `findings.md` and ends the exemption after the user's yes; revert by dropping this point and the rule 11 sentence. The same PR (T3) adds two tools. Trailing prose: `scripts/worker_review.py` drops prose after the reviewer's answer only when it names no severity word (low, medium, high, critical) and no `file:line`; otherwise the review stays NOT CLEAN; the prompt asks for finding lines or NO FINDINGS only. Per-task Claude tokens: `scripts/claude_task_usage.py` reads the session transcript between a real start and end time (`n/a` when unavailable), like `scripts/task_usage.py` for Codex.
53. **Every surface (10 Dec 2026; AGENTS rule 26):** every rule or workflow change states how it applies to each agent and surface (Claude Code, Codex, Vibe, Dot), or why it doesn't. Learning hook: a gap found later is logged in `docs/learning/findings.md` as a "surface gap" finding (rule, surface, what was missing); a second gap on the same rule sends that rule back for a fix; Dot's 5-day review counts surface gaps; revert by dropping this point and AGENTS rule 26.
54. **Standard host tools (10 Dec 2026; AGENTS Commands and rule 11):** the pilot's host checks become the standard path for every PR. The only comparison and feature-branch base is `refs/remotes/github/master`. Local `refs/heads/master` is forbidden. At session start the host fetches `github` in main and gate and copies the same ref from main into the credential-free, remote-free Codex clone (option B). All three must print `local master: none, base = github/master: yes`. Claude and Dot use the host refresh, Codex starts from the copied ref, and Vibe receives the checked diff. Claude Code, Codex, Vibe and Dot omit AI attribution from commits, PR descriptions and comments. Never add a `Co-Authored-By` trailer or a “Generated with/by” line. Headless PR creation uses `gh pr create --body-file` with a substantive description. Review: `uv run --no-env-file python scripts/worker_review.py --branch <b> --commit <sha>` (Vibe in the worker; writes `runs/host/<sha>/review.json`, now with `completed` and a `findings` list of severity and location). Gate: `uv run --no-env-file python scripts/session_host.py gate --branch <b> --full`, both halves in `C:\Worktrees\ArgusWatch-gate` (no `.venv-linux` is built in the main checkout, which holds `.env`); it writes the receipt `runs/host/<sha>/full_gate.json`, and a PR is gated when its head commit has one. `--full` needs a clean review, except findings the user names one by one with `--accept-finding "<file:line>"` (exact match with `review.json`; a location cut at 300 characters can't be accepted; any other medium or high refuses; the receipt and summary list them). `--docs-only` gates a point 52 closeout with no review when every changed file is one of the point 52 files. Raw `gate.py` refuses up front in a checkout that holds `.env` and has no Linux venv, instead of printing FAIL. The Stop hook also accepts the receipt for the current head on a clean tree. `scripts/tree_run.py` (point 51) and the task-usage scripts were standard already; `session_host.py start|resume|end` and `scripts/publish_pr.py` stay pilot-only (point 47a). Per surface: Claude Code fetches the branch into the Codex clone, runs the review, then the gate; Codex can't run host tools from its container, so nothing changes for it in Claude-led sessions (in pilot sessions the host still runs them); Vibe reviews only through `worker_review.py`, model and effort fixed in `scripts/session_checks.py`; Dot runs neither, quotes the exact gate command (with any `--accept-finding` or `--docs-only`) when it relays a yes, and its 5-day review checks that each merged PR had a receipt for its head. Learning hook: receipts per merged PR (target: all) and accepted findings per PR, in `docs/learning/process.md`; a bug traced to an accepted finding is logged in `findings.md`; revert by dropping this point, the two AGENTS Commands lines and the rule 11 words, and restoring raw `gate.sh` as the gate. The PR that adds this is gated with the old path (raw `gate.sh` both halves plus the worker review). Order (owner, 10 Dec): Codex-written code runs on the host (Windows tests, the gate's Windows half) only after its review; before it, only inside the Codex container or the gate's `--linux-only` container. The skill `/review-gate` (`.claude/commands/review-gate.md`) runs these steps; its uses are logged in `docs/learning/skills.md`.

55. **Shared build core (12 Dec 2026):** [Step 4a](plans/step4_shared_core_design.md) is a narrow build-work exception to the MVP-only rule. The roster and indexed sources in `shared_core/` generate role deliveries and the standalone repository guide. After merge and trusted host refresh, every production gate checks the candidate's tracked deliveries and installed Claude commands. Stale or obsolete files and owner-pending copies fail the gate. The host checks fresh evidence for the head and includes its result in a full receipt. Unmanaged direct calls preserve the legacy protocol. The builder reviews the proposal and runs the trusted gate. Codex edits the sources, regenerates tracked deliveries and tests in its container. Vibe uses the trusted installed reviewer prompt and reviews the checked diff without writes. Dot acknowledges a changed checklist by digest and reviews the counts every five days. The owner installs only changed commands via `scripts/migrate_shared_core.ps1`. Record local events under `runs/` and aggregate checks with drift, missed stale files (target zero) and owner-pending copies at closeout in `docs/learning/process.md`. Review impact after 3–5 runs. Revert the core and its trusted integration together and have the owner restore the affected command copies. Step 4b follows the merge of 4a. Until step 5, a Codex job starts only if at least 30% of the 5-hour window is left; otherwise stop and ask the owner. Step 4b starts after a small PR puts pytest and Ruff offline in the Codex container, and step 5 replaces the 30% floor with the budget ladder in [its brief](plans/step5_failover_brief.md) (DECISIONS, 12 Dec).

    **Codex checks:** Run `/opt/checks/bin/python -m pytest <files>` under `timeout` and use `/opt/checks/bin/ruff`. After `uv.lock` changes, export `wheels.lock` and rebuild via `scripts\codex_image.ps1` on the host to supply `wheels/` to Compose. See [the brief](plans/codex_container_checks_brief.md) for recording runs, review and rollback.

## Implementation plan (Phases 2 to 6)

Built in order after the MVP: more workers, then proof they work, then schedules and rules, then Aiakos, then the Learner agent and extras. Evals come before more automation, so nothing runs unattended before its quality is measured.

### Phase 2: Workers, scraping, integrations

| # | Item | Done when |
| --- | --- | --- |
| 19 | Model router upgrade | Every task picks the cheapest fitting model, reads limits from config, and falls back when one fails or hits a limit |
| 20 | Scraper agent | `fetch_url`, RSS and Playwright run inside the scope file; robots.txt and site terms are checked before any scrape |
| 21 | Integrator agent | GitHub MCP, Gmail drafts, Notion and Telegram work through n8n; email is draft only |
| 22 | Schema validation and check gates | Every agent output is checked with Instructor + Pydantic and a code guardrail, whatever the model says; check gates run for the Researcher (every claim has a source that really says it), Scraper (data matches the schema, no empty or duplicate rows) and Integrator (the action really happened, e.g. the draft exists) |
| 23 | Shared memory | An on-demand repo map lists files and functions per repo, built on first open and refreshed after each push; agents save and search notes in pgvector with `nomic-embed-text`; search returns short snippets with file paths, and a past task's result can be found and reused |
| 24 | Outputs library | Reports, scraped data and drafts are saved per run and downloadable from the phone |
| 25 | Task history and search | Any past run can be found by date, agent, project or words |
| 26 | Health page | PC, models, APIs, n8n, heartbeat, last backup and disk space show green, amber or red |
| 65 | Jev trial (optional) | Injection pre-screen on fetched pages, RSS and email, and the Researcher check gate, each tested with and without Jev on 50 labeled public claim/source pairs (cost under 1 cent), then shadow mode; if it passes, Scraper next-click and Integrator/lead sorting follow the same test. Public data only. Kept or dropped on the results |

### Phase 3: Evals and quality

| # | Item | Done when |
| --- | --- | --- |
| 27 | Golden datasets | The MVP golden set grows to every agent, with labelled tasks and clean control cases that must pass |
| 28 | Eval scripts | `eval_agents.py` and `eval_models.py` report accuracy, latency, tokens and cost per agent and model, confirm or replace the provisional orchestrator fallback, and check each context pack stays inside its token budget, as rates such as "4 of 5" |
| 29 | Faithfulness judge | An LLM judge checks answers against sources; calibrated against the user's own labels before it is trusted |
| 30 | Hallucination rate | Claims not found in the source or tool result are counted per agent |
| 31 | Orchestrator tests and leaderboard | Every roster orchestrator runs the orchestrator golden set (10–20 tasks, 3–5 times each) with the same workers, skills and tools; scores for success, right worker and tool, steps, time, tokens, cost and needless approvals go to a leaderboard; shadow mode compares plans on real tasks; the winner becomes the default; re-run monthly and after model updates |
| 32 | Regression gate | `check_regression.py` fails CI if a score drops below the committed baseline; CI uses mocks, real evals run locally |
| 33 | Evals screen | The phone shows each agent's scores over time |
| 67 | Best-of-N (optional) | On request only, a hard task is built twice on separate branches (claude and vibe) on the PC; both run the check gate and you pick the better one from the app; cost shown before it starts. No cloud sandboxes |
| 68 | Feature loop (optional) | For repeatable features that tests can verify: the Coder makes one change per round, runs the locked checks, keeps it if they pass or git undoes it and retries; every round is logged to results.md; stops at a max number of rounds and a token budget; final report goes to Approvals. One feature per loop, never a whole app; the loop can never edit checks/locked/ |
| 69 | UI review loop (optional) | The Coder builds a screen, Playwright takes screenshots, and a verifier on a different model (claude, vibe or a zero-data-retention model) checks them against a design checklist skill; repeats until it passes or hits the stop rules, then goes to Approvals |

### Phase 4: Schedules and compliance

| # | Item | Done when |
| --- | --- | --- |
| 34 | Scheduled Jobs screen | Each n8n job shows its schedule, last run, next run, status, cost, with Run now and Pause |
| 35 | Watchers | Repo checker (nightly), cost auditor (daily, euros and tokens, Claude Pro usage per window) and health check (hourly) run on Ollama; their OpenRouter fallback is paid with zero data retention, never `:free`, since repos and costs are private |
| 36 | Rule packs | Versioned YAML rules with source link, as-of date and "not reviewed by a lawyer"; Pydantic refuses a rule with no plain name, explanation or link |
| 37 | Four labels | Every rule shows law status, applicability, coverage and proof stamp, never mixed |
| 38 | Task profiles | Each task declares personal data, financial data, autonomy and data leaving the device, extending the MVP's private/public flag; that decides which rules apply |
| 39 | Compliance agent | Checks each task plan against the rules before it runs and flags problems, including private data headed to a free-tier model (Antigravity, Grok Build, OpenRouter :free) |
| 40 | Compliance screen | Official links (EUR-Lex AI Act and GDPR, AI Act Service Desk, EDPB, CNPD) with plain explanations and last-checked dates |
| 41 | Law and terms watcher | Every few days it diffs official RSS feeds, law pages and the provider terms pages, summarises changes and asks the user; it never edits a rule by itself |
| 42 | Data protection | Every scraped field is tagged business or personal; personal data is deleted after a set number of days; each item keeps its source and date |
| 43 | Stock watcher | Daily summary after market close from free APIs, linkable to TradeHub; research only, no trading |
| 44 | Lead finder | Weekly search for small accounting firms from Places data, registries, tech detection and job posts, scored with a suggestion; business data only |
| 66 | Proactive fix | A new Sentry error starts an agent that investigates (logs, git history), prepares a fix on a branch with tests, repairing through the feature loop (item 68, Phase 3) until the locked checks pass if that optional loop is turned on, otherwise one check-gated fix attempt, writes a short summary and waits on the Approvals screen; it never merges or deploys by itself |

### Phase 5: Aiakos module

The Aiakos plan of 16 Nov 2026, built as `backend/aiakos/` with its own `aiakos` CLI and an Aiakos tab in the app. It reuses the app's agents, approvals, run folders, logs and costs, and shares the rule packs from Phase 4.

| # | Item | Done when |
| --- | --- | --- |
| 45 | Permission gate and scope file | No run starts without "own app" or uploaded written permission; anything outside the scope file is blocked |
| 46 | Target types | Local test copy by default; an online target needs host rules confirmed, and load or abuse attacks are blocked |
| 47 | Rule Explorer, Applicability Wizard, Law Timeline | Aiakos week 1: `aiakos rules` lists every rule for a target with its reason and link |
| 48 | Evidence Scanner, findings, report, review queue, evidence pack | Aiakos week 2: a readable report on a target, with every uncertain item logged |
| 49 | Red Team agents and the attack slice | Aiakos week 3: at least three attacks run against a test copy, with rates and sample sizes |
| 50 | Fix loop | The Coder agent proposes fixes as a pull request, Aiakos reruns, and the report shows before and after |
| 51 | Aiakos tab | Target, profile, Attack button, live progress, findings and export work from the phone |
| 52 | Self-test | Aiakos runs on this app: prompt injection through scraped pages, excessive agency, tool-call poisoning, approval-channel bypass |
| 70 | MCP server red-team | Aiakos attacks ArgusWatch's own MCP server on a test copy: path escapes outside /projects, injection through tool results, oversized inputs, calling tools outside an agent's list; findings go to the Approvals screen as fix tasks |

### Phase 6: Learner agent and extras

Hermes comes after Phase 3 on purpose: a self-learning agent without evals can make skills worse without anyone noticing.

| # | Item | Done when |
| --- | --- | --- |
| 53 | Hermes in the worker container | Hermes runs as a service on OpenRouter and Ollama, reaches tools only through this app's MCP server, keeps its memory in `hermes/memory/`, has its own cron and messaging gateway off, and stops with the kill switch |
| 54 | `hermes-skill-creator` | Anthropic's skill-creator is adapted for Hermes (steps below), tested on 2–3 skill requests, and committed to `skills/` with its license kept |
| 55 | Skill approval flow | Every new or changed skill goes through code checks and Minos, then arrives on the Approvals screen in the app as a summary card: facts pulled by code, the reviewer's summary and verdict, and test results (pass rate with and without, time, tokens); any red flag opens the full SKILL.md text and diff first; the red-flag word list lives in versioned config (config/red\_flags.yaml) with its own tests; each Minos run is tracked on the Costs screen like any other model call; skill tests on Mistral or Antigravity stop at a daily cap shown on the Costs screen; approve commits it to `skills/`, reject drops or revises it |
| 56 | Skills index and sharing | Every approved skill carries a header (`name`, `for`, `tested_on`, `version`) and is listed in the skills index; the orchestrator attaches matching skills to tasks for any agent tested on that skill |
| 57 | Background learning | Each night n8n starts Hermes's review of the day's `runs/` (repeated workflows, failures, user corrections) on Ollama or a paid OpenRouter model with zero data retention, never `:free`; proposals arrive as a morning notification; rule of three: any workflow repeated 3 times gets a skill proposal; Hermes also reads each run's results.md and proposes "how to work" rules for role cards from repeated mistakes, through Minos and approval; when the user catches a problem after a loop finished, Hermes proposes adding it to that verifier's checklist skill, so the next loop catches it |
| 58 | Skills on request | `/skill` or "make a skill from today's TradeHub fix" from the phone runs the same create, test and approve steps right away |
| 59 | Skills screen | The phone lists every skill with its version, who it is for, test results, last use and a rollback button |
| 60 | Job commands and Agent Library | `/fix`, `/research`, `/leads`, `/stocks`, `/attack` and `/skill` run from saved recipes in `commands/`, with buttons on the home screen; n8n schedules run the same commands; Hermes can propose a new command after a job repeats, with approval |
| 61 | Aiakos Phase 2 attacks as Red Team skills | Canary data, injection suite, privacy and leak tests run as new skills |
| 62 | Voice input | A task can be spoken on the phone |
| 63 | Bigger local models | A graphics card or rented cloud GPU runs larger models for heavier night jobs |
| 64 | Context Optimizer | Weekly at night, on Ollama or a paid OpenRouter model with zero data retention on (never :free), reads the app's Langfuse traces and proposes token savings: shorter role cards, MAP.md, AGENTS.md and tool descriptions, hiding unused MCP tools, smaller result limits. Each proposal runs the golden set before and after (tokens saved, same pass rate), then Minos, then approval in the app, then a pull request the user merges. Never edits anything itself; never touches hooks, approval rules, locked checks or allow-list grants. Keeps notes on what worked; Hermes can turn repeated wins into skills. Also writes a weekly MCP report from the traces: per tool use count, error rate, speed and result size, tools agents misuse or retry, and multi-step workarounds. Misuse goes to Hermes for a skill proposal (Minos and approval); a missing or broken tool goes to the user only, since skills can never add tools; wording and result-size fixes go through its normal flow. Built after Minos (item 55) |

### How the Learner works

Hermes learns in two ways. **Skills** are know-how: how to do a job, shared with every agent after approval. **Memory** is know-the-user: preferences, projects and past sessions, kept in Hermes's own notes and searchable. Hermes is a worker under the orchestrator: it receives tasks from the queue, returns results to the run folder, and reaches the rest of the system only through MCP tools such as `run_test_task` and `propose_skill`. It never talks to other agents directly.

1. **Trigger:** the nightly review finds a repeated job, a failure or a correction in agents' own steps and the user's corrections, never in raw scraped or outside text, or the user asks with `/skill` or in words.
2. **Load:** Hermes opens `skills/hermes-skill-creator/SKILL.md` and follows its steps, using its memory of the user and projects.
3. **Draft:** it writes the new `SKILL.md`, with its header, and 2–3 test prompts in `evals/evals.json`.
4. **Test:** each test runs with and without the skill. A skill meant for Hermes is tested by Hermes's own subagents on its own model. A skill meant for the Coder or Researcher is tested through `run_test_task`, which the orchestrator runs on Mistral or Antigravity; Hermes never calls `vibe` or `agy` directly.
5. **Score:** pass rate, time and tokens; weak results are revised before anything is sent.
6. **Approve:** `propose_skill` sends the skill through code checks and Minos, which writes the summary card for the Approvals screen in the app; any red flag from the code or the reviewer opens the full text and diff before approval; approve commits to `skills/` and adds it to the skills index, reject drops or revises.
7. **Use:** next time the job comes up, the orchestrator finds the skill in the index and attaches it to the task. Unattended use needs the golden set to pass too.

Hermes's memory stays on, in `hermes/memory/`: no secrets or passwords in it, personal data deleted on the same schedule as scraped data, files open for the user to read and edit, and backed up daily. Postgres/pgvector stays the shared memory for all other agents.

### Install when Phase 6 starts

1. In the worker container, install Hermes with its Linux install script from the [Hermes docs](https://hermes-agent.nousresearch.com/docs).
2. Run its setup and pick OpenRouter as provider, with Ollama for night jobs. Do not pick Anthropic or sign in with Claude.
3. In `hermes/` config: connect this app's MCP server, filter tools to its allow-list, turn off Hermes's cron and messaging gateway, and keep its memory on in hermes/memory/.
4. On the PC, in Claude Code (interactive, on the Pro plan), install the original: `npx skills add anthropics/skills@skill-creator` (if the CLI rejects it, use the full form `npx skills add https://github.com/anthropics/skills/tree/main/skills/skill-creator`).
5. Copy it to `skills/hermes-skill-creator/`, keep `LICENSE`, and add the note "Based on Anthropic's skill-creator, modified for Hermes".
6. Adapt it with Claude Code, using the original skill-creator to build and test the new one:
   - Claude subagents → Hermes subagents, or the orchestrator's queue for Mistral and Antigravity skills
   - `claude -p` description tuning → an OpenRouter model, or descriptions written by hand
   - browser results viewer → results sent to the Approvals screen
   - `.skill` package → a git commit to `skills/`
   - Claude-specific wording → neutral wording for any model
   - add the rules: no new tools or permissions, approval before use, golden set before unattended use
7. Test `hermes-skill-creator` on 2–3 skill requests, approve it, and commit it.

## Testing and evals

The structure follows Receipt Ghostbuster: fast, fixed checks with mocks in CI, and real model evals run locally against committed baselines.

**Check gate.** No worker reports to the orchestrator until its result passes a check. Cheap code checks run first (tests, lint, schema, scope); an LLM judge on a different model from the worker runs only when code checks can't decide (for private tasks the judge is Ollama or a paid OpenRouter model with zero data retention on, never :free). A failed check goes back to the worker once with the reason; a second fail goes to the orchestrator marked "failed check". The Coder gate is in the MVP (code checks only, no extra model cost); the Researcher, Scraper and Integrator gates come in Phase 2 (item 22). If a diff changes any test file in a task that is not about tests, the check fails and the change goes to Approvals. Every gate result is saved in the run folder and traced in Langfuse.

**Windows and Linux runs (5 Dec 2026).** The build's check gate runs the whole suite twice: on the Windows host (`uv run pytest`) and on Linux in a container (the throwaway test container of `scripts/linux_tests.sh` now, the `api` container from PR (d)); for Codex's work the Windows run comes after Vibe's diff review (v2 point 22). It passes only if both runs pass, and any test skipped on one system must run on the other: Linux-only tests (the MCP server's symlink, hard-link and no-follow cases) run in the container, Windows-only tests (the guard hook's Windows path spellings) on the host.

**Limits get locked tests (6 Dec 2026).** Any new limit (a cap, budget or timeout) added in a fix round gets a locked test in the same round: the boundary passes, one over is refused with the chosen reply, nothing is stored or published. A probe script is not enough; the PR's mutation check (break each limit on purpose, the tests must fail) confirms it.

**Test fixtures write LF (5 Dec 2026).** A test that writes a fixture file writes LF line endings (`write_text(..., newline="\n")` or `write_bytes`), so it passes the same on Windows and Linux: on Windows `write_text` writes CRLF, and git tools that ignore the host's system config (`autocrlf`) then see different bytes. The throwaway test container mounts `/tmp` with `exec`, so tests that run a script from `tmp_path` work on Linux too.

**Loop stop rules.** Every loop (check-gate retries, feature loop, UI review loop, proactive fix) has a maximum number of rounds and a token budget, stops when two rounds in a row make no progress, and retries a failed tool call once before reporting it. Each round's exact feedback (test output, errors, screenshots) is passed to the next round and logged to `results.md`.

| Layer | What it checks | Where it runs |
| --- | --- | --- |
| Unit | Schemas, command parsing, per-agent tool filtering, tool result size limits, model router, cost math, budgets, allow-lists, quoted-data wrapper | CI |
| Integration | MCP tools, CLI wrappers (timeouts, crashes, rate limits, bad output), database, GitHub and n8n with mocks | CI |
| End to end | A full task: phone → orchestrator → workers → approval → result | CI with mocks, locally for real |
| Safety | Path escape, push to `master`, budget overrun, kill switch, prompt injection in a scraped page, messages from other Telegram chats, approval timeout, passkey recovery, per-repo lock, reboot recovery | CI |
| Scheduled jobs | Law and terms watcher spots a change, ignores a non-change, and asks for approval | CI with fixture pages |
| Evals | Accuracy, faithfulness, hallucination rate per agent and model | Locally, results committed |
| Regression | Scores against the committed baseline | CI on mocks, locally on real numbers |
| Skills (Phase 6) | Each new or changed skill: its own tests with and without it, then the golden set; a skill that asks for a tool outside the allow-list is refused; an injection test plants an instruction in the source run data, and the drafted skill must not contain it; planted bad skills must be flagged by the code checks and Minos; each Context Optimizer change runs the golden set before and after, and a planted change that removes a safety instruction or adds a tool must be refused | Worker container, results to Approvals |

**Metrics tracked per agent and model**

1. Schema pass rate
2. Accuracy against golden answers
3. Faithfulness to sources
4. Hallucination rate
5. Tool and agent choice accuracy
6. Latency and cost per task

Every score is reported as a rate with its sample size, such as "4 of 5", and a small sample is flagged.

## Risks and open items

| Risk | How the plan handles it |
| --- | --- |
| The stack dies and nothing says so | healthchecks.io heartbeat every 5 minutes; a missed ping alerts from outside the PC |
| A leaked bot token opens the approval gate | Bot accepts only the user's chat id; app approvals need a passkey; token in `.env` only |
| The phone with the passkey is lost | Offline recovery codes; re-enrolment only with a one-time token from a command run on the PC; a wipe command on the PC as the last resort |
| An approval waits for hours | Per-task timeout, 2 hours by default and 10 hours overnight; then denied, run stopped safely, user notified |
| Windows 10 gets no free security updates, and the PC is reachable from the phone | Upgrade to Windows 11 or extended updates before week 4; Tailscale only, no open ports |
| OpenSSH opens a door on the home network | Key-only login; Windows Firewall allows port 22 only from Tailscale addresses |
| Someone gets into the Claude or Mistral account and uses Desktop Commander on the PC | 2FA recommended on the Mistral account and the Claude sign-in email; Desktop Commander is the user's admin channel only, never an agent tool |
| The container's CLIs pick up the user's personal connectors (Gmail, Drive, Desktop Commander, databases) | The worker container has its own clean CLI settings with only the app's MCP server; checked in the Definition of done |
| An agent changes the orchestrator to one it prefers | `set_roster` works only from the app with a passkey; agents can only read the roster |
| Windows restarts for updates | Tailscale (service, "Run unattended") is back at boot; Docker Desktop starts only at sign-in (no auto-login) and the heartbeat reports the gap until then; unfinished runs resume from their last finished step |
| The disk or the PC fails | Daily backup of Postgres, `runs/`, `skills/`, `commands/` and Hermes's memory to a second location, 14 days kept, restore tested; CLI logins and n8n credentials redone by hand in about 30 minutes |
| A scraped page hides instructions for the agents | Quoted-data wrapper on all outside text; injection test in CI; Aiakos self-test in Phase 5 |
| An agent loops and burns credits | Step and cost budgets per task; a hard cap on each OpenRouter key from day one; cost auditor |
| Agent runs use up Claude Pro limits and leave the user's own Claude rate-limited | Cap on orchestrator calls per usage window; heavy orchestrator jobs when the user is not using Claude; Pro usage on the Costs screen; `vibe` or the paid fallback when capped |
| The orchestrator fallback plans badly | Fallback is a paid model, never `:free`; provisional pick replaced by Phase 3 eval results |
| Traces with personal data leave the PC (Langfuse Cloud) | EU region; secrets and personal data masked before sending; self-hosted Langfuse is one setting away |
| The Langfuse free plan runs out | Traces sent only from the wrapper, so nothing is counted twice; usage checked after the first month; switch to self-hosted if needed |
| A learned skill makes results worse, or turns injected outside text into standing instructions | Hermes added only after Phase 3; every skill tested with and without, then the golden set; code checks and Minos on a different model; user approval in the app from a summary card, with full text and diff when anything is flagged; skills drafted only from agents' own steps and user corrections; injection test; rollback from git |
| Hermes and the orchestrator act as two brains | Hermes is a worker under the orchestrator; its cron and gateway are off; its memory holds only its own notes; it reaches the system only through the queue and MCP tools; n8n, Telegram through n8n and pgvector stay in charge |
| A skill tries to widen its own access | Skills cannot add tools or permissions; MCP allow-list enforced in code; refused in tests |
| Hermes's memory keeps personal data | No secrets in it; same retention rules as scraped data; files open for the user to read and edit; reviewed by the compliance agent |
| Provider terms change, such as the paused Agent SDK credit coming back | Terms pages watched by the law and terms watcher; every model reachable through the router, so one setting swaps a provider |
| Private code or personal data reaches a free tier (Antigravity, Grok Build, OpenRouter `:free`) that may train on it | Free tiers get public material only; `grok` orchestrates public tasks only and `agy` is a public-only worker; the router checks each task profile; compliance agent flags private data |
| Antigravity quota is shared with your personal Google AI use and hard to predict (5-hour windows plus a weekly limit with a long cooldown) | The router caps agy per day in config and shows its use on the Costs screen; when the cap or quota is hit, research falls back to OpenRouter :free |
| Jev's data policy and zero data retention are unknown, and it has no EU routing; a wrong Jev answer could pass a bad result | Public data only until verified; it never replaces code checks; unsure answers go to the LLM judge; each seat passes a with/without test and shadow mode first; version pinned and re-tested on change |
| Antigravity is slow (about 74 s per answer) | Used for research, not for long orchestration; its jobs run in the background |
| Two tasks corrupt one repo | Per-repo lock; second task queues |
| A bad command damages files | Agents limited to `/projects`; code runs in the worker container; branches and pull requests only; GitHub token without delete or admin |
| Local models are slow on CPU | Night jobs only; small models; cloud first |
| Scraping breaks site rules or GDPR | robots.txt and terms check; business data only; retention timer; source log |
| The plan is large for one person | MVP set at six weeks with a cut order; 25–30 hours a week, about 150–180 hours for the MVP; each phase ships before the next starts |

**Open items**

- [ ] Hours per week: answered, 25–30 and sometimes more
- [ ] Final app name: decided 1 Dec, ArgusWatch
- [ ] Windows 11 upgrade or extended updates
- [ ] Size of the orchestrator cap per Claude Pro usage window, after a week of real use
- [ ] Second backup target: an external USB drive (first target is restic to OneDrive, decided 2 Dec 2026)
- [ ] Langfuse after the first month: stay on the free Cloud plan or switch to self-hosted
- [ ] Grok Build and OpenCode: keep as optional workers or drop, after testing
- [x] Start date of week 1: 2 Dec 2026 (answered)

## Reference links

- [AI Act on EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj) — the EU AI law; high-risk duties moved to 2 Dec 2027 by the Digital Omnibus, transparency duties apply from 2 Aug 2026
- [GDPR on EUR-Lex](https://eur-lex.europa.eu/eli/reg/2016/679/oj) — rules for handling personal data
- [Digital Omnibus changes (Orrick)](https://www.orrick.com/ja-JP/Insights/2026/07/EU-AI-Act-Update-Digital-Omnibus-Finalizes-8-Compliance-Changes) — summary of the new AI Act deadlines
- [Anthropic consumer terms](https://www.anthropic.com/legal/consumer-terms) — rules for Claude Pro, including the bot and script clause
- [Claude Code legal and compliance](https://code.claude.com/docs/en/legal-and-compliance) — subscription sign-in and ordinary individual use
- [Use the Claude Agent SDK with your Claude plan](https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan) — the separate credit was paused; `claude -p` uses the plan's normal limits
- [Mistral EU consumer terms](https://legal.mistral.ai/terms/eu-consumers-terms-of-service/?lang=en) — personal use of Vibe, effective 8 Oct 2026
- [Mistral Vibe 2.0](https://mistral.ai/en/news/mistral-vibe-2-0/) — the Vibe CLI included in the Mistral plan
- [Google Antigravity terms](https://antigravity.google/terms) — the additional terms for Antigravity and its CLI
- [Google forum reply on headless `agy`](https://discuss.ai.google.dev/t/is-orchestrating-the-official-agy-cli-headless-mode-from-paperclip-allowed-on-a-personal-google-ai-pro-account/184785) — spawning the unmodified binary as a local child process, with conditions
- [Antigravity CLI guide (Real Python)](https://realpython.com/antigravity-cli/) — Antigravity CLI replaced Gemini CLI in June 2026
- [Grok Build data governance (AI Policy Desk)](https://www.aipolicydesk.com/blog/xai-grok-build-coding-agent-enterprise-data-governance-2026) and [Grok Build guide (Tailkits)](https://tailkits.com/tools/grok-build/) — differing reports on training defaults
- [OpenRouter rate limits](https://openrouter.ai/docs/api/reference/limits) — free-model limits and how $10 of credits raises them
- [Langfuse EU data residency](https://langfuse.com/resources/engineering/langfuse-eu-data-residency-gdpr) and [Langfuse pricing](https://langfuse.com/pricing) — EU region and free-plan limits
- [Hermes Agent docs](https://hermes-agent.nousresearch.com/docs) — install, providers, MCP, skills and memory
- [Hermes Agent guide (Better Stack)](https://betterstack.com/community/guides/ai/hermes-agent/) — how its review every 10 turns and skill creation work
- [Skill Creator (AgenticSkills)](https://agenticskills.io/skills/skill-creator) — Anthropic's skill-creator, Apache-2.0, source of `hermes-skill-creator`
- [Receipt Ghostbuster](https://github.com/Aimilios94/Receipt-Ghostbuster) — source of the test and eval structure
- Aiakos: MVP and implementation plan (16 Nov 2026) — source of the agent safety rules, rule packs and red-team module
- [Jev on OpenRouter](https://openrouter.ai/docs/guides/community/jev) — the TypeSafe decision model, docs and pricing
- [Jev 1.14 model page on OpenRouter](https://openrouter.ai/models/typesafe/jev-1.14) — pricing and data policy, watched by the law and terms watcher
- [TypeSafe docs](https://docs.typesafe.ai/concepts/system-one) — Jev's maker; check here for terms and data policy
