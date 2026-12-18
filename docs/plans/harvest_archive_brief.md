# Brief: archived alarms and findings must not fire again (`harvest_check.py` archive fix)

Task type: small host-script fix with tests. Coder per routing: Codex GPT-6.2 Sol, medium (round 2 would be Sol high, AGENTS rule 29). Independent check: Vibe on the final head; no Astra (no hook, gate or lock code).

## Smallest version that gives the owner the benefit

`scripts/harvest_check.py` decides "has this alarm fired before" only from `docs/learning/alarms.md`. Moving old rows to an archive therefore makes old alarms fire again. The fix: every place that reads the logged alarms also reads `docs/learning/alarms-archive.md` (missing file = empty). The recurring-findings count reads `docs/learning/findings-archive.md` the same way. After this, the two logs (both at their 150-line cap) can be archived by hand in a records PR.

Places to change (read-only reads, no new write path): `check()` (`logged`/`seen`), `record_lesson_alarms()` (`seen`), the `logged` list passed to `learning_review.lesson_alarm_count` and `outcomes_line`, and `harvest_signals.finding_rows` input at the `recurring(...)` call. Pattern to copy: how `process-archive.md` is already read next to `process.md` (history line near the end of `check()`).

## Left out on purpose

- Moving any rows: that is a records PR after this one merges (owner approves the archive move).
- Cap logic (`_append_rows`, 150 lines): unchanged; archive lines do not count toward the cap.
- Archiving automation or a new script: not needed for the benefit.
- `skipped-cell` / `false-rate` keys: they use the same `seen`, so they are covered by the same change; no extra code.

## Approved behaviour that must not change

An alarm fires once per (alarm, subject). Cap of 150 lines and the 3-per-run budget stay. All existing proposed and locked tests pass unchanged (`test_harvest_check.py`, `test_harvest_signals.py`, `test_learning_review.py`); the summary states whether any broke (target 0).

## Limits and stop conditions

- Stop only if a locked test expects an alarm whose key is in an archive file to fire again.
- Stop only if a locked test expects `harvest_check.py` to refuse a missing archive file.
- Do not change gate, review or hook files (L-20261215-01); stop and report if the fix seems to need one.

## Tests, mutation, report

New tests (in `checks/proposed/harvest_archive/`, never in the locked folder): (1) a row only in the archive does not fire again; (2) same row in neither file fires once; (3) missing archive file works; (4) a lesson alarm and a finding recurrence read the archive too; (5) archive lines do not use up the 150-line cap. Each fails on the old head, passes on the new. Mutation: run the mutation script on the changed lines, at least 90%, report mutant count and score together. Four-line summary and `## Usage` block; say whether earlier tests broke.

## Learning hook (AGENTS rule 15)

Records: a row in `docs/learning/fix-rounds.md` per round (task type, model, effort, round, cause, result). Measured by alarms that re-fire after an archive move (target 0). Reviewed in the 5-day workflow review. Revert: remove the archive read; the logs stay as they are.
