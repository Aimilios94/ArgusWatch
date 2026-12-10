# STATUS

## For me

- Where we are: #41 merged (master 60038e5, standard host tools, PLAN 54). `/review-gate` skill on `chore/skill-review-gate`, reviewed and gated with itself (first use); PR open, waiting for your merge.
- Next: PR (d) spec + estimate of its share of Claude's weekly limit, then the owner decides; PR (d) on Opus high (`/effort high`); then the cleanup PR on Codex.
- Waiting for you: the merge of the skill PR; the go/no-go on PR (d) after its estimate.
- Costs (10 Dec ~19:50 UTC): Claude session 16%, week 17% (Usage page: at this pace it runs out Tue afternoon, before the Wed 16 Dec 20:00 reset), no paid overflow; Codex 5h 59%, week 9%; Mistral Vibe €2.59 of €255.
- Open risks: the hourly vault sync task is not created; `session_host.py` silently picks sol medium if model flags are left out.

Updated 2026-12-10 (Claude Opus 5.5 medium; label `low: Codex`).

## Done
- #38: `worker_review.py` drops harmless trailing prose (fails closed, inflected severity words count); `scripts/claude_task_usage.py`; PLAN 45 (spend cap is not red), 50 (model flags per surface), 52 (status-only closeouts: raw gate), 53 and AGENTS 26 (every surface). Review: 1 medium + 1 low fixed, then CLEAN with 2 accepted lows. Gate Windows 1049, Linux 1074.

## Branch and PRs
- On `feat/host-tools-standard` (PLAN 54); PR open, waiting for the owner's merge.

## Next
1. Done 10 Dec: the 6 tests are mutation-checked and locked (PR from `chore/locks-2026-12-10`).
2. Next Claude session, before PR (d): approve the pilot tools as standard (the owner's yes), then draft the skill "fetch branch into clone, worker review, gate" with its tracking hook (uses, rounds per use, failures, revert).
3. PR (d) on Opus: limits + api + PgRunStore (MVP item 7, the Claude-only baseline); count Claude tokens per task with `scripts/claude_task_usage.py --session <id>` (always with `--session`).
4. After PR (d): one cleanup PR, routed to Codex (owner, 10 Dec: Claude's weekly pace is tight): the nightly reviews only what is new since its last run, plus the to-dos below.
5. In the cleanup PR, propose an optional head-to-head test rule (owner, 10 Dec): Claude and Codex do the same small task in separate copies of the repo, Vibe reviews both, and both results are logged side by side (tokens, time, rounds, findings, which one the owner merges). Routing notes count wins per task type; if head-to-heads never change a routing decision, the rule is removed. Rare: about once per task type.

## To-dos (for the cleanup PR)
- Proposal (owner, 10 Dec): the routing status (PLAN 45) also uses the pace, i.e. projected use at the window's reset, not just the current %; a window that is green now but projected to run out before its reset shows amber. Trigger case: 10 Dec, Claude weekly 17% with the Usage page warning it runs out Tuesday afternoon, before the Wed 16 Dec 20:00 reset.
- Nightly: mark old approved locks (highs 1–3, `9b0ba61`, `f25c899`) "accepted, older than the rule"; fix the nightly temp-folder cleanup "access denied" on `.pyd` files (every night since 7 Dec, `runs/nightly/last_run.log`).
- Guard hook: allow exactly `gate.sh … --allow-locked <paths>` and `session_host.py gate … --allow-locked <paths>` (findings 10 Dec), so no scratch scripts are needed.
- `session_host.py`: make `--model`/`--effort` required or print them before launch; trim `docs/prompts/codex/end-session.md` (3,502 chars, cap 3,500); Dot confirms its resume command (`claude --resume <id> --model <m> --effort <e>`) in its self-report.
- `claude_task_usage.py`: worktree sessions' transcript folders (accepted low); free-text locations (locked-test replacement); exclude `.claude/` and `.vibe/` from ruff format; gate check for fenced files; #57; full-model-name line in the Codex start prompt (3,497 of 3,500); vault script and dated balances.

## Open
- The hourly vault sync task is still NOT created (show the `schtasks` command first, after the vault script merges).
