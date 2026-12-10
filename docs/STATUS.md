# STATUS

## For me

- Where we are: PR (d) on `feat/pr-d-api-runstore`; d1 done (redis/arq/fakeredis, `backend/Dockerfile`, allowlist `.dockerignore`, `backend/app/main.py`, compose `api` with the shared `x-projects-mounts` block; worker's `docker compose config` identical before/after; throwaway smoke test healthy).
- d2 done: migration 0002 (nullable `role`, `deadline` on `run`; owner's option A), `backend/app/runs/pg_store.py`, `main.py` uses `PgRunStore`; proposed tests in `checks/proposed/runs/` (9 offline incl. d1's `main.py`, 3 integration; passed on a throwaway Postgres, twice).
- d3 done (spec-free baseline): `backend/app/safety/repo_lock.py` (Lua-atomic lock with owner token + TTL, FIFO ticket queue with dead-ticket expiry, renewal that stops the work with `LockLost`, re-queue as a fresh deferred arq job); `fakeredis[lua]` dev extra; proposed tests in `checks/proposed/queue/` (20 with fakeredis + a real arq worker, stable over 4 runs; 1 integration on a throwaway Redis 8, passed twice).
- d4 done: `backend/app/queue.py` (`enqueue_repo_task` refuses a repo without its own regular `AGENTS.md` with `RepoRefused`); proposed tests `checks/proposed/queue/test_agents_md.py` (the symlink case skips on Windows, runs in the Linux gate half).
- d5 done: `api-test` service (profile `test`), `checks/proposed/stack/test_api_compose_static.py`, MAP/AGENTS/PLAN item 7, 5 DECISIONS rows; `api` is up (main DB migrated 0001+0002, see `runs/2026-12-10T2028_pr-d/summary.md`); `api-test` 5 passed.
- Review of 68d058b: REVIEW CLEAN, 4 lows all fixed in round 1 (26fa7c8; one real: `hold()` returned a result after the lock was lost).
- Mutation check done: Codex 24/40 (2 runs: the first stopped at the baseline because `TestClient` hangs in its sandbox) + host 5/8 on `main.py`; Claude closed the 15 real gaps (all re-checks killed; 4 equivalent accepted); row in `docs/learning/process.md`, 4 findings in `findings.md`.
- 5341767: REVIEW CLEAN (no findings), GATE PASS (win 1172, linux 1197). Owner's yes (10 Dec) to the whole list: path edits, 7 locks (new `checks/locked/queue/`), docs, `api-test`, re-review, gate with `--allow-locked`, push, PR via `gh pr create`.
- Locks done in this commit. If this session stops (owner: stop at a commit if the session passes 90 % before the push; resume after the 00:00 UTC reset): sync the clone, `worker_review.py`, gate with `--allow-locked` from a scratch .sh, push, `gh pr create`.
- Cleanup PR, first item (owner, 10 Dec): `checks/locked/auth/test_auth_pg.py` compares only the database name (no URL in a failure message; the test database uses the real Postgres login): proposed copy at the same path, brought to the owner with the exact `git mv -f`.
- Next (owner's order, 10 Dec): mutation check → Claude fixes gaps → review of the final head → host gate → one question with the locks, push and PR. Locks then add `checks/locked/queue/` (new subfolder) and MAP's locked list.
- Session: 784adf3c-8912-4a13-80c9-8ff0a82ab6bd (Claude Opus 5.5 high).
- `.env`: `MCP_TOKEN_SECRET`, `WEBAUTHN_RP_ID`, `WEBAUTHN_ORIGIN` set by the owner (10 Dec). No passkey enrolment until the real tailnet name is in.
- Review notes (owner, 10 Dec): the Vibe prompt must explicitly check `.dockerignore` (allowlist only, `.env` never let in) and `backend/Dockerfile` (no secrets, no host ports).
- Brake (owner, 10 Dec): continue while weekly % + remaining PR (d) high estimate + 10 % reserve < 70 %. d1: 3.65M total tokens, week 20 → 21 %; d2: 2.5M (measured at 20:54). Remaining estimate corrected to ~11 % (21 + 11 + 10 = 42 %).
- Costs this week (10 Dec ~20:00 UTC): Claude session 16%, week 17% (Usage page: at this pace it runs out Tue, before the Wed 16 Dec reset); Codex 5h 59%, week 9%; Mistral €2.59 of €255.
- Open risks: Claude's weekly pace is tight (PR (d) estimate 9–17%); the hourly vault sync task is not created.

Updated 2026-12-10 ~20:43 UTC (Claude Opus 5.5 high; label `normal`; session 784adf3c-8912-4a13-80c9-8ff0a82ab6bd).

## Done
- #40: 6 tests locked after a mutation check (33/50 → 50/50). #41: standard host tools (PLAN 54): `worker_review.py` + `session_host.py gate --full` with a receipt, `--accept-finding`, `--docs-only`, raw gate refuses in the main checkout, Stop hook reads the receipt; 2 tests locked. #42: `/review-gate` skill, first live use REVIEW CLEAN + GATE PASS.

## Branch and PRs
- On `feat/pr-d-api-runstore` (on master cee9ee0, #43 merged). No open PRs.

## Next
1. Fresh session: PR (d) per `docs/plans/pr-d.md` (Claude codes d1–d5 on Opus high; d3 repo lock spec-free; Codex mutation check only, Claude fixes gaps; commit + STATUS + Claude % after each sub-task).
2. After PR (d): the cleanup PR, routed to Codex: nightly reviews only new commits, plus the to-dos below.
3. In the cleanup PR, propose the optional head-to-head rule (Claude vs Codex on the same small task, Vibe reviews both, logged side by side; removed if it never changes routing; about once per task type).

## To-dos (cleanup PR)
- Routing uses the pace (projected use at reset): a window green now but projected to run out before its reset shows amber (owner, 10 Dec).
- Nightly: mark highs 1–3 (`9b0ba61`, `f25c899`) "accepted, older than the rule"; fix the temp-folder "access denied" cleanup (every night since 7 Dec).
- Guard hook: allow exactly `gate.sh … --allow-locked <paths>` and `session_host.py gate … --allow-locked <paths>`; `/start-session` fetches origin first.
- `session_host.py` model flags required or printed; trim `docs/prompts/codex/end-session.md` (3,502 > 3,500); skip socket-needing async tests in the Codex sandbox; `claude_task_usage.py` worktree sessions; free-text review locations (locked-test replacement); ruff format skips `.claude/` and `.vibe/`; gate check for fenced files; #57; full-model-name line in the Codex start prompt; vault script and dated balances; the hourly vault sync task (show the `schtasks` command first).
