# STATUS

## For me

- Where we are: #35 (pilot closeout, session-plan rule) and #36 (gate deadlines, review fixes) are merged; master is at b8122df.
- Next: T3, Claude per-task token counts, then PR (d). T3's first item is the review-prose follow-up for `worker_review.py`.
- Waiting for you: lock OKs for four proposed tests after Codex checks them (from 10 Dec 16:33); end-of-session usage numbers.
- Costs: Claude week 1% used, no paid credits (spend cap €100.06 of €100); Codex week 99%; Mistral €2.16 of €255.
- Open risks: the review receipt still refuses when Vibe adds prose after its findings; the hourly vault sync task is not created.

Updated 2026-12-09 (Claude Sonnet 5.5; planned Opus; Codex was red).

## Done
- #35: pilot closeout, session-plan rule (AGENTS 25, PLAN 50), lessons and findings. #36: gate deadlines and tree kill (PLAN 51), `worker_review.py` in the repo, parser accepts both formats, per-run container label.
- Nightly timeout diagnosed: `master` passed (237 s); three old heads timed out. Deleted the two `review-*` branches and `chore/codex-orchestrator` (local and remote).

## Branch and PRs
- On `chore/end-session-2026-12-09b` (this closeout, push after your OK). No open PRs.

## Next
1. T3 on `chore/claude-task-usage` (Claude · Opus medium): FIRST item: `worker_review.py` may strip trailing prose only if it fails closed (any stripped text mentioning low, medium, high, critical or a file:line keeps the review NOT CLEAN); the prompt asks Vibe for finding lines or NO FINDINGS only. Then per-task Claude tokens (real start/end, `n/a` if unknown).
2. PR (d): limits + api + PgRunStore (the Claude-only baseline).
3. Later: free-text locations (locked-test replacement), exclude `.claude/` and `.vibe/` from ruff format, gate check for fenced files, #57, full-model-name line in the Codex start prompt once under 3,500 chars, vault script and dated balances.

## Open
- The hourly vault sync task is still NOT created (show the `schtasks` command first, after the vault script merges).
- Lock OKs pending (file by file, after a Codex mutation check): `test_task_usage.py`, `test_nightly_timeout.py`, `test_gate_timeouts.py`, `test_review_formats.py`.
