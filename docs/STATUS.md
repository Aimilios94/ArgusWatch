# STATUS

## For me

- Where we are: PR (d) (#44: `api` service, `PgRunStore`, Redis repo lock, `AGENTS.md` refusal) is merged; MVP item 7's code is in, and it was the Claude-only baseline.
- What's next: land `chore/github-master-base` first. Option B is decided: copy `refs/remotes/github/master` from main into the remote-free, credential-free Codex clone. The full cleanup PR follows, starting with the `test_auth_pg.py` password-leak fix.
- What waits for you: copy the staged commands and settings, approve the proposed test replacements, then builder review and gate. Migrate the three checkouts only after merge.
- Costs this week: Claude session 80%, week 26% (week resets Wed 16 Dec 20:00); Codex 5h 65%, week 10%; Mistral Vibe €2.86 of €255, API €0.02 of €25.50.
- Open risks: Claude's week is 26% used 1 day after the reset (the alarm flagged PR (d)'s session use: 46 vs a median of 20); the hourly vault sync task is not created.
- Open item: week 2 signed off by the owner (11 Dec); passkey enrolment stays open until week 4's app.

Base migration updated 2026-12-11. Usage figures above are from 2026-12-10.

## Done
- #44 merged: d1 `api` service (multi-stage `backend/Dockerfile`, allowlist `.dockerignore`, no host port); d2 migration 0002 + `PgRunStore`; d3 repo lock (Lua, FIFO tickets, `LockLost`, arq re-queue); d4 `enqueue_repo_task` refuses a repo without its own `AGENTS.md`; d5 `api-test` (profile `test`). 7 tests locked (new `checks/locked/queue/`).
- Review: 3 rounds (4 lows fixed, one real fail-open in `hold()`); Codex mutation 24/40 + host 5/8, all 15 real gaps closed; GATE PASS a498846. Run: `runs/2026-12-10T2028_pr-d/summary.md`.
- PR (d) used ~6% of the week (20 → 26) against the plan's 9–17% estimate; 42.2M Claude tokens; Codex 0.10M.

## Branch and PRs
- `chore/github-master-base` was created from `b0142ed`, the merge of PR #46. Builder sync, review and gate are pending.

## Next
1. The comparison of the Codex pilot vs the Claude baseline (PR (d)): planned vs real usage, fix rounds, review findings, mutation scores, minutes (data: `docs/USAGE.md`, `docs/learning/routing.md`, both run summaries); verdict on Codex as the coder goes to the owner.
2. The cleanup PR on Codex, first item: `checks/locked/auth/test_auth_pg.py` compares only the database name (no URL with the real Postgres password in a failure message): proposed copy at the same path, brought to the owner with the exact `git mv -f`.

## Small PR after 4a merges, before 4b (owner, 12 Dec)
- The Codex container gets pytest and Ruff offline (bake them into `docker/codex/`), so Codex runs real tests and Ruff itself: today the image has neither, the clone's `.venv` is empty and the uv cache is memory-backed (4a.4 ran without both; what 4a.3 used is gone).

## For the 21 Dec vault check (owner; step 4a)
- A roster/core bookmark, and the five-hour % left on `_live/usage.md`. 4b later adds the applied-lessons page and an alarms bookmark.

## To-dos (cleanup PR)
- `backend/app/mcp/run_tools.py`: `MCPError(ErrorData(...))` without `message` (a `TypeError`, not "Run audit unavailable.").
- Review prompt: a per-PR focus slot (the owner's `.dockerignore`/Dockerfile checks went into static tests this time).
- Codex sandbox: skip socket-needing async tests and Starlette `TestClient`; the host re-checks those mutations.
- Nightly: mark highs 1–3 (`9b0ba61`, `f25c899`) "accepted, older than the rule"; record the nightly highs and mediums; fix the temp-folder "access denied" cleanup.
- Routing uses the pace (projected use at reset): green now but projected to run out before the reset shows amber.
- Guard hook: allow exactly `gate.sh … --allow-locked <paths>` and `session_host.py gate … --allow-locked <paths>`.
- `session_host.py` model flags required or printed; `claude_task_usage.py` worktree sessions; free-text review locations; ruff format skips `.claude/` and `.vibe/`; gate check for fenced files; #57; full-model-name line in the Codex start prompt; vault script and dated balances; the hourly vault sync task (show the `schtasks` command first); the optional head-to-head rule (Claude vs Codex on one small task).
- Vibe review time limit: reviews already come close to 300 s.
- Gate warning when a branch diff passes 150,000 bytes (before it hits the 200,000 review cap).
- Give the Codex clone a readable usage file (`runs/usage/latest.json` is only in main), so Codex doesn't stop at its budget check.
