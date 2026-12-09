# STATUS

## For me

- Where we are: #35 (pilot closeout, session-plan rule) and #36 (gate deadlines, review fixes) are merged; master is at b8122df.
- Next: T3, Claude per-task token counts, then PR (d). T3's first item is the review-prose follow-up for `worker_review.py`.
- Waiting for you: lock OKs for four proposed tests after Codex checks them (from 10 Dec 16:33); the skill draft comes after T3's prose follow-up.
- Costs: Claude session 30%, week 5%, no paid credits (spend cap €100.06 of €100 reached); Codex week 99%; Mistral Vibe €2.38 of €255.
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
3. After T3's prose follow-up: draft the skill "fetch branch into clone, worker review, gate" with its tracking hook (uses, rounds per use, failures, revert); owner OK given. Next session: say when `/model` must be switched before the first task if the plan names another model.
4. Later: free-text locations (locked-test replacement), exclude `.claude/` and `.vibe/` from ruff format, gate check for fenced files, #57, full-model-name line in the Codex start prompt once under 3,500 chars, vault script and dated balances.

## Open
- The hourly vault sync task is still NOT created (show the `schtasks` command first, after the vault script merges).
- Decision for next session: are end-of-session docs PRs exempt from the Vibe review (AGENTS rule 11)? If yes, write the exemption into AGENTS.md and docs/PLAN.md; if no, `/end-session` must include the review. #37 was merged without one on the owner's call (raw gate only).
- The 9 Dec fix-rounds alarm (6 rounds) is real but approved (review shakedown).
- Lock OKs pending (file by file, after a Codex mutation check): `test_task_usage.py`, `test_nightly_timeout.py`, `test_gate_timeouts.py`, `test_review_formats.py`.
