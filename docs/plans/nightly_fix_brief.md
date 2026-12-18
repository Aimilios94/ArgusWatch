# Brief: nightly review fix, part 1 of L2 (draft, owner approves before any code)

Branch `feat/nightly-fix` from `refs/remotes/github/master`, after L1a. Task type: edit of `scripts/nightly_review.py` with tests. Coder per routing: Codex GPT-6.2 Sol, medium (round 2 = Sol high, AGENTS rule 29). Check: Vibe on the final head; no Astra unless the diff touches a hook, gate or lock file. Not part of this brief: the night queue, reruns, flaky list, draft fixes (rest of L2).

## What is wrong (read from `runs/nightly/` and the script, 18 Dec)

`state.json` still holds `github/master` at f4fde0c (3 Dec). Every night re-reads 545 commits and 525 diff parts. The tests run first on 8 branches at up to 10 minutes each (80 minutes), and the 40-minute model clock started before them, so the model gets 0 minutes and reviews 0 parts. A partial run never advances the state, so the next night is the same. Result: 0 of 525 parts reviewed, with 53 findings that are noise from commits already merged.

## Smallest version that gives the owner the benefit

1. **Starting point.** A one-time `--reset-baseline` writes `state.json` so each branch starts at its last commit before the start of the previous UTC day (so tonight reviews today's commits, not 545). The report that night says: "Baseline reset: N commits before <sha> were not reviewed" and the old state is kept as `state.before-reset.json`.
2. **Time for the review.** The model clock starts after the tests. Tests run only on `github/master` plus branches with new commits, at most 3 branches, 10 minutes each (30 minutes at most). The model gets its own 40 minutes after that. The 2-hour kill limit in the `.cmd` stays.
3. **Save progress.** `parts.json` is rewritten after every reviewed part (atomic write), so a kill, reboot or timeout keeps what was done. A branch's state moves forward to the newest commit whose diff parts are all reviewed, so a partial night leaves only the unreviewed tail for the next one.
4. **Only new commits.** Unchanged: the range is "commits no earlier run reviewed"; the fix is that the state now advances.

## How we know something was skipped

- The first report lines say: `Coverage: X of Y parts reviewed, Z commits unreviewed since <sha>` (partial) or `complete`; skipped parts are listed with the reason (time, model error, tests not run on branch B).
- `runs/nightly/coverage-history.json` keeps one line per night (parts reviewed, parts skipped, oldest unreviewed sha); the report shows the last 7 nights. Two partial nights in a row print `REPEATED PARTIAL` at the top of the report.
- A reset is never silent: the skipped-commit count and range are in that night's report and in `state.before-reset.json`.

## Left out on purpose

- Wake-PC and missing-report alarm, queue, reruns, flaky list, morning merge report, night Astra and mutation: rest of L2.
- A bigger model or a different review prompt; the findings quality question.
- The temp-folder delete error in `nightly_review.cmd` (named in the L2 list; separate small change).
- Reviewing the 545 old commits: closed as one batch (reason "0 of 525 diff parts reviewed"), logged after the archive PR.

## Approved behaviour that must not change

Read-only: the script never edits, commits or pushes. The report file and its name pattern; the locked nightly tests (`test_nightly_coverage.py` and the other nightly tests) pass unchanged.

## Limits and stop conditions

- Stop only if a locked nightly test expects the state to stay unchanged after a partial run.
- Stop only if a locked nightly test expects the model clock to start before the tests.
- Check both against the locked tests before launching.
- Limits get tests with a realistic input (a copy of the real 525-part `parts.json`) plus one over the limit.

## Tests, mutation, report

Proposed tests in `checks/proposed/nightly_fix/`, each failing on the old head: reset writes the day-before state and keeps the old file; model clock starts after tests; tests capped at 3 branches; progress saved after each part and after a simulated kill; state advances only past fully reviewed commits; coverage line, history file and `REPEATED PARTIAL`. Mutation at least 90% with mutant count. Four-line summary and `## Usage` block.

## Learning hook (AGENTS rule 15)

Records: `coverage-history.json` (local), a `fix-rounds.md` row per round. Measured by parts reviewed per night and nights with coverage `complete`. Reviewed in the 5-day workflow review. Revert: restore `state.before-reset.json` and the old script.
