# STATUS

## For me

- Where we are: #40 merged (master e6ca51b, 6 tests locked). Task 2 approved (owner, 10 Dec): standard host tools on `feat/host-tools-standard`; Codex astra high writing spec + proposed tests (started 19:02 UTC, run folder `runs/2026-12-10T1905_host-tools/`, session 1b39d9d8).
- Next: Codex sol medium codes; docs lines (AGENTS, PLAN 54/52, MAP, dot.md, seeds, process); stop_gate.py patch for the owner's Copy-Item; gate with today's path (raw gate.sh both halves + worker review); then the skill draft; then PR (d) on Opus high.
- Waiting for you: OK on the shown DECISIONS row; later the Copy-Item for `stop_gate.py` and the lock OKs.
- Costs (10 Dec ~18:15 UTC): Claude session 11%, week 13%, no paid overflow (spend cap €100.06 of €100); Codex 5h 10%, week 2% (18:48); Mistral Vibe €2.46 of €255.
- Open risks: the hourly vault sync task is not created; `session_host.py` silently picks sol medium if model flags are left out.

Updated 2026-12-10 (Claude Opus 5.5 medium; label `low: Codex`).

## Done
- #38: `worker_review.py` drops harmless trailing prose (fails closed, inflected severity words count); `scripts/claude_task_usage.py`; PLAN 45 (spend cap is not red), 50 (model flags per surface), 52 (status-only closeouts: raw gate), 53 and AGENTS 26 (every surface). Review: 1 medium + 1 low fixed, then CLEAN with 2 accepted lows. Gate Windows 1049, Linux 1074.

## Branch and PRs
- On `chore/locks-2026-12-10` (6 locks, findings and learning rows); PR open, waiting for the owner's merge.

## Next
1. Done 10 Dec: the 6 tests are mutation-checked and locked (PR from `chore/locks-2026-12-10`).
2. Next Claude session, before PR (d): approve the pilot tools as standard (the owner's yes), then draft the skill "fetch branch into clone, worker review, gate" with its tracking hook (uses, rounds per use, failures, revert).
3. PR (d) on Opus: limits + api + PgRunStore (MVP item 7, the Claude-only baseline); count Claude tokens per task with `scripts/claude_task_usage.py --session <id>` (always with `--session`).
4. After PR (d): one cleanup PR: the nightly reviews only what is new since its last run, plus the to-dos below.
5. In the cleanup PR, propose an optional head-to-head test rule (owner, 10 Dec): Claude and Codex do the same small task in separate copies of the repo, Vibe reviews both, and both results are logged side by side (tokens, time, rounds, findings, which one the owner merges). Routing notes count wins per task type; if head-to-heads never change a routing decision, the rule is removed. Rare: about once per task type.

## To-dos (for the cleanup PR)
- `session_host.py`: make `--model`/`--effort` required or print them before launch; trim `docs/prompts/codex/end-session.md` (3,502 chars, cap 3,500); Dot confirms its resume command (`claude --resume <id> --model <m> --effort <e>`) in its self-report.
- `claude_task_usage.py`: worktree sessions' transcript folders (accepted low); free-text locations (locked-test replacement); exclude `.claude/` and `.vibe/` from ruff format; gate check for fenced files; #57; full-model-name line in the Codex start prompt (3,497 of 3,500); vault script and dated balances.

## Open
- The hourly vault sync task is still NOT created (show the `schtasks` command first, after the vault script merges).
