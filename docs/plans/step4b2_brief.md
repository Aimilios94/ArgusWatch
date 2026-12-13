# Step 4b.2: harvest, alarms and the gate

Role: coder. Model: GPT-6.2 Sol, medium. Branch `feat/shared-core-4b`.
Read `AGENTS.md`, then `docs/learning/expertise/codex.md`, then
`docs/plans/step4_shared_core_design.md` sections 4, 6, 7, 8 and 10.
Do phase 4b.2 only. No regeneration sweep, installs or locks (that is 4b.3).

## Harvest (`scripts/harvest_check.py`, design §6)

Local, no model calls. Keep the existing checks, including the single-run spike. New alarms go in `ALARMS`,
once per (alarm, subject). Dry run writes nothing.

1. `pr-trend`: latest five PRs against the five before, as in "Trend calculation". Compare like with like:
   per PR, or per session of the same kind, never a five-PR session against single runs. Missing data is
   "unavailable", never zero. Add the PR id and first gate outcome as trailing columns in `docs/USAGE.md`.
2. `recurring-bug`: 3 or more confirmed findings of the exact `Type`; propose a regression or hook.
3. `core-event-loss`: 1 or more failed core-event writes; show the count and the runs.
4. Worked well: one `docs/learning/process.md` line only with evidence of a first-attempt gate pass and no
   fix rounds.
5. Retirement to `docs/learning/retired.md`, keeping the original text.
6. Every fourth Dot review: list the `docs/learning/` files with no documented use. Delete nothing.

## Gate (`scripts/gate.py`)

7. **Lesson enforcement (owner, 13 Dec).** The gate FAILS if the PR adds or materially revises a lesson with
   neither an applied change nor a stated reason with a `next-review` date. Use
   `scripts/lesson_evidence.py`, trusted code against the candidate checkout, base = the gate's merge base.
   Pass as `--prior` the earlier commits that new or revised lessons cite; the checker still verifies each.
   Invalid input or a checker error fails the gate. An expired deferral on an untouched lesson does NOT fail
   the gate: print nothing for it there, closeout still fails on it.
8. **Failed core-event writes (owner, 13 Dec).** When `core_events.record` fails in `gate.py` or
   `generate_core.py`, append one line (time, run, head, operation) to `runs/gate/core-event-failures.jsonl`,
   and keep the warning. If that write fails too, warn; never change the gate result because of it.
9. **Compatibility.** Keep the legacy stdout and JSON exactly. In a passing core-aware run, stdout and the
   `last.json` and receipt keys stay as they are. A lesson failure adds its lines to the output and to
   `gate_failures.md`, and earns no full receipt.
10. **Nothing weakened.** No existing check, condition, exit code or refusal in `gate.py` is removed or
    loosened. List every changed line of `gate.py` in your report with its effect. The builder checks each
    one, as in 4a.4, before committing.

## Closeout lesson check (owner, 13 Dec)

These change `scripts/lesson_evidence.py`, which closeout runs. The gate run of item 7 writes no alarms.

A. **Expired deferrals.** An expired deferral on an untouched lesson makes closeout FAIL and writes an alarm to
   `docs/learning/alarms.md`. Closeout can't pass until the lesson is renewed with a reason and a new
   `next-review` date, or applied.
B. **Re-verify applied lessons.** At each closeout, check every applied lesson's evidence again, including
   unchanged ones: the cited file and section still exist and the digest still matches the current content. A
   mismatch writes an alarm and fails closeout, so a reverted change is noticed.

Both alarms go in `harvest_check.py`'s `ALARMS`, once per (alarm, subject). A repeat run still fails.

## Also

11. Command sources, hook index and MAP for the above; DECISIONS rows as proposals only, in your report.
    Regenerate with `scripts/generate_core.py --write --root .` if a source changes.

## Tests (each must be able to fail)

* `checks/proposed/shared_core/test_harvest_signals.py`: `test_median_windows`, `test_recurrence`,
  `test_worked_well`, `test_alarm_replay`, plus core-event loss.
* `checks/proposed/shared_core/test_learning_review.py`: `test_retire_preserves_text`, `test_fourth_review`,
  `test_outcomes`.
* In `checks/proposed/shared_core/test_lesson_evidence.py`: an expired untouched deferral fails closeout and
  records one alarm; renewing or applying it passes; reverting an applied change fails and records one alarm.
* A gate test in `checks/proposed/shared_core/`: a bad new lesson fails; a good one passes with unchanged
  stdout; an untouched expired deferral passes; a failed event write is recorded and the result is unchanged.

## Checks (required)

* `/opt/checks/bin/python -m pytest` on `checks/proposed/shared_core`, `checks/locked/shared_core` and the
  existing harvest and gate tests, under `timeout`.
* `/opt/checks/bin/ruff check --no-cache` and `ruff format --check` on the Python files you changed.
* Mutate the new alarm and gate conditions one at a time; report killed and survived.

A run without pytest AND Ruff results from `/opt/checks` counts as a failure.

## Limits

* Owner reading at 13:17 UTC: 5-hour window 70% left (30% used, resets in 2h 32m), week 82% left.
  `usage.py` after fix round 1: 32% used. `runs/usage/latest.json` isn't available in the clone; don't stop
  for that.
* Under 30% of the 5-hour window left: stop and say so.
* No network, no uv, pip or docker. Don't commit. Never read `.env`. Don't touch `checks/locked/`,
  `.claude/` or `.vibe/`. No new dependencies. LF newlines. No AI attribution.
* If the design and a locked test disagree, stop and name the test.

## Report

`git diff --stat`; the `gate.py` line list; test and Ruff results with where they ran; tests skipped; mutation
score; anything off the design.
