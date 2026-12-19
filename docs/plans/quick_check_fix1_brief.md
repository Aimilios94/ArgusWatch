# Brief: quick check fix round 1 (two lows from the Vibe review)

Branch `feat/quick-check`, start head 7b68f33 (43da31e rebased onto the new github/master; full SHA from the launcher). Coder: Codex GPT-6.2 Sol, medium (rule 29: round 1 uses the routed model and effort). Cause of the round: the brief (it did not ask for child timeouts or the `.env*` rule). Check: Vibe on the final head, then the full gate; no Astra.

## Smallest version that gives the owner the benefit

Two changes in `scripts/quick_check.py` and nothing else:

1. **Timeouts.** The ruff and pytest child processes run through `scripts/tree_run.py` (`tree_run.run(..., timeout=...)`, already in the repo; do not edit it). Limits: ruff 120 seconds, pytest 900 seconds, named constants. On a timeout the whole process tree is ended (tree_run does this), the script prints `QUICK FAIL: <tool> timed out after <N> seconds` and the result is FAIL with a nonzero exit code; it never prints PASS. Stage logging still records the run (result FAIL); a logging problem still never changes the result.
2. **No `.env*` copy.** `unindexed_renames` never copies, reads or writes a file when any part of its path (folder or file name) starts with `.env`, compared case-insensitively. This holds for both the old and the new side, including the blob read for deleted files. Such a file is simply left out of the rename comparison; it still counts as a changed file under its own path.

## Left out on purpose

- The other three lows (byte cap on test files, number of rotated logs, Windows-only main-checkout guard): owner decision, review date 2026-12-24.
- Any other change to selection, stages, rotation or the report.
- Edits to `scripts/tree_run.py` or any gate, hook or lock file.

## Approved behaviour that must not change

All 36 proposed tests in `checks/proposed/quick_check/` pass unchanged (the summary says whether any broke; target 0). The no-gate-replacement line, `NO TESTS FOUND` and QUICK INCOMPLETE behaviour, and the exit codes stay as they are.

## Limits and stop conditions

- Stop only if a locked test expects `tree_run.py` to be unchanged by this branch (do not change it) or expects a child tool to run without a deadline.
- Stop only if an existing proposed quick_check test expects a hung child to be waited on.
- Checked against the locked tests by the builder before launching: no locked test names `quick_check.py`.

## Tests, mutation, report

New tests added to `checks/proposed/quick_check/` (existing tests unchanged), each failing on 7b68f33: a fake child that sleeps past a tiny limit gives FAIL with the reason, the tree is killed (the child's own child is also gone) and no PASS; ruff timeout and pytest timeout each; a logging failure during a timeout does not change FAIL; a fake `.env`, `.env.local` and `sub/.ENV.prod` (made in a temp repo, never a real file) are not copied into the scratch folder (assert on the scratch folder contents or the copy calls) while a normal renamed file still is detected. Mutation script on the lines changed in this round, at least 90%, with count. Four-line summary and `## Usage` block; say whether earlier tests broke.

## Learning hook (AGENTS rule 15)

A `fix-rounds.md` row for this round (task type, model, effort, round 1, cause brief, result, variants yes/no) goes in the summary, not in the code commit; records are added by the builder in a records PR. Measured by Vibe lows on the next quick-check-style script. Reviewed in the 5-day workflow review. Revert: restore 7b68f33.
