# STATUS

## For me

- Where we are: the 6 tests are locked (#40) and the host tools are standard (#41); the `/review-gate` skill (#42) and this closeout wait for your merge.
- Next: PR (d) in a fresh session, on Opus high, following `docs/plans/pr-d.md`; after it, the cleanup PR on Codex.
- Waiting for you: merge #42 and this closeout PR; at the start of PR (d), run `/effort high`.
- Costs this week (10 Dec ~20:00 UTC): Claude session 16%, week 17% (Usage page: at this pace it runs out Tue, before the Wed 16 Dec reset); Codex 5h 59%, week 9%; Mistral €2.59 of €255.
- Open risks: Claude's weekly pace is tight (PR (d) estimate 9–17%); the hourly vault sync task is not created.

Updated 2026-12-10 ~20:05 UTC (Claude Opus 5.5 medium; label `normal`; session 1b39d9d8).

## Done
- #40: 6 tests locked after a mutation check (33/50 → 50/50). #41: standard host tools (PLAN 54): `worker_review.py` + `session_host.py gate --full` with a receipt, `--accept-finding`, `--docs-only`, raw gate refuses in the main checkout, Stop hook reads the receipt; 2 tests locked. #42 (open): `/review-gate` skill, first live use REVIEW CLEAN + GATE PASS.

## Branch and PRs
- On `chore/end-session-2026-12-10b` (stacked on #42's branch; adds `docs/plans/pr-d.md`, AGENTS/PLAN review-order line, logs). Open PRs: #42 and this closeout.

## Next
1. Fresh session: PR (d) per `docs/plans/pr-d.md` (Claude codes d1–d5 on Opus high; d3 repo lock spec-free; Codex mutation check only, Claude fixes gaps; commit + STATUS + Claude % after each sub-task).
2. After PR (d): the cleanup PR, routed to Codex: nightly reviews only new commits, plus the to-dos below.
3. In the cleanup PR, propose the optional head-to-head rule (Claude vs Codex on the same small task, Vibe reviews both, logged side by side; removed if it never changes routing; about once per task type).

## To-dos (cleanup PR)
- Routing uses the pace (projected use at reset): a window green now but projected to run out before its reset shows amber (owner, 10 Dec).
- Nightly: mark highs 1–3 (`9b0ba61`, `f25c899`) "accepted, older than the rule"; fix the temp-folder "access denied" cleanup (every night since 7 Dec).
- Guard hook: allow exactly `gate.sh … --allow-locked <paths>` and `session_host.py gate … --allow-locked <paths>`; `/start-session` fetches origin first.
- `session_host.py` model flags required or printed; trim `docs/prompts/codex/end-session.md` (3,502 > 3,500); skip socket-needing async tests in the Codex sandbox; `claude_task_usage.py` worktree sessions; free-text review locations (locked-test replacement); ruff format skips `.claude/` and `.vibe/`; gate check for fenced files; #57; full-model-name line in the Codex start prompt; vault script and dated balances; the hourly vault sync task (show the `schtasks` command first).
