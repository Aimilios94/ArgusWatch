# Brief: nightly crash report gets its traceback back (round on `feat/nightly-fix`)

Owner decision 19 Dec: fix now, because this branch caused it, and without it nobody can see why a night run crashed. Nothing else changes.

## Problem

On master a crashed nightly's report ends with the traceback in a fenced block, and starts with exactly `The review crashed; nothing was changed.` then `Coverage: partial (review crashed)`. On this branch the crash handler in `scripts/nightly_review.py` (the `except Exception` in `main`) writes `The review crashed.`, the coverage line and metrics, and no traceback. Vibe found it (low).

## What to do

1. The crash report keeps the existing structure (REPEATED PARTIAL banner, coverage line, metrics, baseline note) and ALSO contains, at the end, a fenced block with the traceback, as on master.
2. The first two lines under `## Result` of a crash report are again exactly `The review crashed; nothing was changed.` and `Coverage: partial (review crashed)`, as master and the old locked test `test_8_crash_report_says_partial_review_crashed` expect. If the journal can have grown, keep the sentence true by wording only the state and parts files in the sentence the old test requires: do not change that sentence; if you think it is false, stop and say so.
3. No secrets in the output. Before the traceback is written: replace the home directory path with `~`; replace the value of every environment variable whose name contains KEY, TOKEN, SECRET, PASSWORD or CREDENTIAL (case-insensitive, value at least 6 characters) with `[redacted]`; keep at most the last 60 lines and 8000 characters of the traceback. Never read or print any `.env` file.
4. Add tests to the existing proposed file `checks/proposed/nightly_fix/test_nightly_recovery.py` (do not rename it): (a) a forced crash puts the exception type and message and a traceback line in the report; (b) a fake environment variable named like `FAKE_API_TOKEN` with a generated value is absent from the report while the traceback is still there; (c) the traceback is cut to the limits; (d) the first two result lines are exactly the master wording. Generated data only.
5. Run the proposed tests from a temp copy with the three replacement files applied over the old ones, as before, and report the count.

## Do not

- Change any other behaviour of `nightly_review.py`, the three replacement files, or any locked file.
- Edit `docs/learning/` or any records file.

## Limits and stop conditions

- Stop only if a locked test expects the traceback to be ABSENT from a crash report.
- Stop only if the exact master wording of item 2 cannot be kept without breaking a locked test other than the three replaced ones.
- Fix rounds follow AGENTS rule 29; report what you changed in the summary, old and new lines of the crash handler.
