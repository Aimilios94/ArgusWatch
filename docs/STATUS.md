# STATUS

## For me

- Where we are: #39 merged (master 1efeeb5). Branch `chore/locks-2026-12-10`: mutation check 33/50, fix round (17 cases) 50/50, commit d8f4e6d; Vibe review of the proposed tests running (session 1b39d9d8, 10 Dec ~18:45 UTC).
- Next: Vibe findings, then the 6 lock OKs file by file; then pilot tools + skill draft; then PR (d) on Opus high.
- Waiting for you: 6 lock OKs (file by file, after the mutation check); the yes to make the pilot tools standard.
- Costs: Claude session 30%, week 5%, no paid overflow (spend cap €100.06 of €100); Codex week 99%; Mistral Vibe €2.38 of €255.
- Open risks: the hourly vault sync task is not created; `session_host.py` silently picks sol medium if model flags are left out.

Updated 2026-12-10 (Claude Opus 5.5 medium; label `low: Codex`).

## Done
- #38: `worker_review.py` drops harmless trailing prose (fails closed, inflected severity words count); `scripts/claude_task_usage.py`; PLAN 45 (spend cap is not red), 50 (model flags per surface), 52 (status-only closeouts: raw gate), 53 and AGENTS 26 (every surface). Review: 1 medium + 1 low fixed, then CLEAN with 2 accepted lows. Gate Windows 1049, Linux 1074.

## Branch and PRs
- On `chore/end-session-2026-12-10` (this closeout, status and log files only: raw gate, PLAN 52). No open PRs.

## Next
1. After Codex resets (10 Dec 16:33 UTC): Codex (sol, medium) mutation check, then lock the 6 proposed tests, asking the owner file by file: `test_task_usage.py`, `test_nightly_timeout.py`, `test_gate_timeouts.py`, `test_review_formats.py`, `test_review_prose.py`, `test_claude_task_usage.py`.
2. Next Claude session, before PR (d): approve the pilot tools as standard (the owner's yes), then draft the skill "fetch branch into clone, worker review, gate" with its tracking hook (uses, rounds per use, failures, revert).
3. PR (d) on Opus: limits + api + PgRunStore (MVP item 7, the Claude-only baseline); count Claude tokens per task with `scripts/claude_task_usage.py --session <id>` (always with `--session`).
4. After PR (d): one cleanup PR: the nightly reviews only what is new since its last run, plus the to-dos below.
5. In the cleanup PR, propose an optional head-to-head test rule (owner, 10 Dec): Claude and Codex do the same small task in separate copies of the repo, Vibe reviews both, and both results are logged side by side (tokens, time, rounds, findings, which one the owner merges). Routing notes count wins per task type; if head-to-heads never change a routing decision, the rule is removed. Rare: about once per task type.

## To-dos (for the cleanup PR)
- `session_host.py`: make `--model`/`--effort` required or print them before launch; trim `docs/prompts/codex/end-session.md` (3,502 chars, cap 3,500); Dot confirms its resume command (`claude --resume <id> --model <m> --effort <e>`) in its self-report.
- `claude_task_usage.py`: worktree sessions' transcript folders (accepted low); free-text locations (locked-test replacement); exclude `.claude/` and `.vibe/` from ruff format; gate check for fenced files; #57; full-model-name line in the Codex start prompt (3,497 of 3,500); vault script and dated balances.

## Open
- The hourly vault sync task is still NOT created (show the `schtasks` command first, after the vault script merges).
