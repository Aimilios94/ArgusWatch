# Brief: nightly review fix, part 1 of L2 (owner approved 19 Dec; target the run of 20 Dec at 02:00 UTC)

Branch `feat/nightly-fix` from `refs/remotes/github/master`. Task type: edit of `scripts/nightly_review.py` with tests, plus three changed locked tests as proposed replacements. Coder per routing: Codex GPT-6.2 Sol, medium (rule 29: round 1 at the routed model and effort; round 2 same model, one effort higher). Check: Vibe on the final head, then the host gate; no Astra (no hook, gate or lock-helper code). Do not run any full gate while the 02:00 nightly job is running.

## What is wrong (measured, 19 Dec)

- The full test suite on `github/master` takes 743 s on this PC; the nightly limit is 600 s, so its tests have timed out every night.
- `state.json` still holds `github/master` at f4fde0c (3 Dec), so every night re-reads 545 commits and 525 diff parts.
- The 40-minute model clock starts before the tests, so tests and failures use it up: 0 of 525 parts reviewed, 53 findings that are noise.

## Smallest version that gives the owner the benefit

1. **Tests.** Run tests only on `github/master` (every PR already has a full gate). Timeout `TEST_TIMEOUT_S = 1200` (20 min, 1.6 times the measured 743 s). Text "timed out after 20 min". Command line unchanged.
2. **Model clock.** The 40-minute review clock starts after the tests. A test timeout, failure or crash never reduces it. Tests (at most 20 min) plus review (40 min) stay under the 2-hour limit in `nightly_review.cmd`; if the numbers do not fit, stop and show them.
3. **Complete means complete.** A night is `complete` only if the master tests finished (passed or failed, not timed out) AND every diff part was reviewed. Otherwise `partial`, with the reason.
4. **Remember reviewed parts.** Parts are remembered by a hash of their content (already so in `parts.json`). A branch's state advances only when every part in its range is reviewed (already so). The next night skips parts already reviewed and starts with the oldest open ones. New: after each reviewed part its hash is appended to a journal file `parts-journal.txt` (flushed), read at the start of the next run together with `parts.json`, and merged and removed after a normal end, so a kill, reboot or timeout keeps the work. `parts.json` and `state.json` stay untouched on a crash (locked tests pin this).
5. **Baseline.** A one-time `--reset-baseline` sets each branch's state to the newest commit on master's first-parent history from before the start of the previous UTC day (commit dates of rebased commits are not used). The old state is saved as `state.before-reset.json` and a second reset never overwrites that file (it stops with a message). The report of that night says how many commits were not reviewed.
6. **Report.** The first lines say `Coverage: complete` or `partial`, parts reviewed of total, commits unreviewed since a sha, and whether master tests finished. They also show the average seconds per part (this night) and how many nights the open parts would take at that rate (open parts divided by parts per night, rounded up).
7. **History.** `runs/nightly/coverage-history.json` keeps one entry per night (date, parts reviewed, parts skipped, tests finished yes or no, oldest unreviewed sha) and only the last 90 nights. Two partial nights in a row print `REPEATED PARTIAL` at the top.

After the merge, the builder runs the reset once, from trusted main, before the 02:00 run of 20 Dec.

## How we know something was skipped

The coverage line, the skipped-part list with reasons, the unreviewed-commit count, `coverage-history.json` and `REPEATED PARTIAL`. A reset is never silent: the skipped-commit count and range are in that night's report and in `state.before-reset.json`.

## Left out on purpose

- Wake-the-PC and missing-report alarm, queue, reruns, flaky list, morning merge report, night Astra and mutation: rest of L2.
- A bigger model, a different review prompt, the findings quality question.
- The temp-folder delete error in `nightly_review.cmd`.
- Reviewing the 545 old commits (closed as one batch, finding 61).
- Tests on branches other than master (their PR gates cover them).

## Approved behaviour that must not change

Read-only: the script never edits, commits or pushes. Report file name pattern. Locked tests pass unchanged except the three named below.

## Locked tests this brief changes (owner approved the change in principle, 19 Dec)

Write proposed replacements at the same relative path under `checks/proposed/nightly/` (AGENTS rule 2; the builder moves them with `git mv -f` after the owner's lock approval; the first run put them under `checks/proposed/nightly_fix/replacements/` and the builder moved them), and keep the old files untouched in the locked folder:
- `test_nightly_timeout.py`: `TEST_TIMEOUT_S == 600` becomes `== 1200`; the "10 min" expectations become "20 min".
- `test_nightly_test_output.py`: command unchanged; timeout `600` becomes `1200`; "timed out after 10 min" becomes "timed out after 20 min"; the review fixture runs on `github/master` only, and a case with other branches asserts the tests run only on master.
- `test_nightly_coverage.py`: "complete" needs the master tests finished and every part reviewed; tests on other branches are not required; wording of the existing cases follows.
Nothing else in the locked nightly tests changes. In the summary list each changed line (old and new).

## Limits and stop conditions

- Do NOT stop for the locked tests that say `state.json` and `parts.json` stay unchanged after a cut-short, crashed or `--no-model` run (`test_state_stays_when_the_model_review_is_cut_short`, `test_no_model_run_leaves_the_state_alone`, `test_no_model_or_crashed_review_keeps_both_files`, and the legacy-key cursor case). They stay true and must keep passing: the new design writes progress only to the new `parts-journal.txt`, so those two files are untouched in those cases. Keep the existing per-branch state handling and `--no-model` behaviour (no model call, no state file created, tests not required). Only the three replacement files change.
- Stop only if a locked test other than the three above expects a state or parts file to CHANGE in a way the journal design forbids, or expects the tests to run on branches other than master in a file other than the three.
- Stop only if a locked test other than the three above expects the model clock to start before the tests.
- Stop only if a locked test expects the nightly output folder to contain exactly `state.json`, `parts.json` and the reports (the journal is a new file).
- Checked against the locked nightly tests by the builder before launching (19 Dec): only the three files above conflict.
- Limits get tests with generated data of the same size (525 parts, 90 nights), never a copy of real repo content, plus one over the limit.

## Tests, mutation, report

Proposed tests in `checks/proposed/nightly_fix/`, each failing on the old head: master-only tests; 1200 s; model clock after tests and unaffected by a test timeout or failure; complete only with finished tests and all parts; journal survives a simulated kill and is merged; `parts.json` and `state.json` unchanged on a crash; baseline from first-parent history ignoring commit dates; second reset refuses and keeps the saved state; report lines (average per part, nights needed); history capped at 90 nights; `REPEATED PARTIAL`. Mutation at least 90% of non-equivalent mutants with the count. Four-line summary and `## Usage` block; say whether earlier tests broke (target 0, except the three named files). Do not edit any file under `docs/learning/` or any log; the builder adds the records.

## Learning hook (AGENTS rule 15)

Records: `coverage-history.json` (local), a `fix-rounds.md` row per round (added by the builder). Measured by parts reviewed per night, nights with `complete`, and nights to clear the backlog. Reviewed in the 5-day workflow review. Revert: restore `state.before-reset.json` and the old script.
