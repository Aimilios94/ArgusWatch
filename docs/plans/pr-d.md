# PR (d): day-one limits + `api` service + PgRunStore (MVP item 7)

Approved by the owner on 10 Dec 2026; starts in a fresh session. Source: `docs/plans/week2-fences.md` items 5–7.
This is the Claude-only baseline that the Codex verdict (AGENTS rule 11, PLAN 28) is compared against.

## Rules for this PR (owner, 10 Dec)
- Claude codes everything, on Opus at high effort (`/effort high` before d1).
- This scope is the spec for d1, d2, d4 and d5. **d3 (repo lock) stays spec-free** as the baseline (v2 point 15).
- Mutation check before the locks: Codex (gpt-6.2-sol, medium) checks only; **gaps are fixed by Claude**, not Codex.
- After each sub-task: commit, update `docs/STATUS.md`, and report the Claude session and weekly %.
- Count Claude tokens per sub-task with `scripts/claude_task_usage.py --session <id>` (always with `--session`).
- Review and gate with `/review-gate` (worker review, then `session_host.py gate --full`); Codex code is not involved.

## Scope
| Sub-task | What | Size |
|---|---|---|
| d1 | `redis` and `arq` dependencies; new `backend/Dockerfile`; compose `api` service (FastAPI + MCP server, no host ports, `restart: unless-stopped`, health check, the worker's `/projects` mount and env masks in one shared block, `checks/locked/` read-only, secrets only as `${NAME:?}`) | medium |
| d2 | `PgRunStore`: Postgres version of `RunStore` and `RunAccessStore` (SQLAlchemy Core async + asyncpg, tables from migration 0001); the app uses it when the database is configured, `MemoryRunStore` stays for tests | medium |
| d3 | Per-repo lock, `backend/app/safety/repo_lock.py` (spec-free baseline). From the week 2 plan: one task per repo, first in first out; key = resolved path under `/projects`; Redis key with an owner token and a time limit, renewed while the task runs; only the owner releases it; a task that can't get the lock is re-queued as a fresh deferred arq job (never waits inside the job, never uses arq's retries or job timeout) | hard |
| d4 | The queue refuses a task on a repo with no `AGENTS.md` | easy |
| d5 | `MAP.md`, `AGENTS.md` stack line, a `DECISIONS.md` row (shown first), PLAN item 7 status; proposed tests for each piece, `-m integration` on real Postgres and Redis inside the `api` container | medium |

Not in scope: the GitHub and OpenRouter tokens (the owner created them; nothing uses them before the push tool).

## Done when (week 2 plan, item 7)
- The gate passes (`uv run pytest`, `-m integration` with real Postgres and Redis, ruff), receipt for the head.
- Vibe reviews the diff before the PR; proposed tests pass the mutation check and are locked with the owner's OK.
- A live demo of each point with its output in the run summary.

## Estimate (10 Dec, before starting)
- Measured today: 18:00–19:50 UTC, 28.7M total tokens (346k without cache reads) while the weekly reading went 13% → 17%: about 7M total tokens per 1% of the week (upper bound; includes the owner's chat).
- PR (d): Claude codes and tests at high effort, about 3–5× today's orchestration-only rate; 4–6 hours over 2–3 sessions; about 60–120M total tokens = **9–17% of the week**.
- Fit (rule 17): 17% + 17% (high end) + 10-point reserve = 44%: fits the week. The 5-hour window is the real limit: plan for 2–3 windows, commit + STATUS after each sub-task.
- Risk: the Usage page projected (10 Dec) that Claude's week runs out Tuesday afternoon at the current pace; the cleanup PR is routed to Codex. Compare the estimate with the actual in the run summary and `docs/learning/routing.md`.

## Session plan
| Step | Agent · model · effort | Role |
|---|---|---|
| d1–d5 code and tests | Claude · Opus 5.5 · high | writes |
| Mutation check | Codex · GPT-6.2 Sol · medium | checks only |
| Review | Vibe · Mistral Large 4 · medium | reviews |
| Relays | Dot | relays approvals (resume with `claude --resume <id> --model claude-opus-5-5 --effort high`) |
