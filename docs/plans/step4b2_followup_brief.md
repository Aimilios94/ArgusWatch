# Step 4b.2 follow-up: reworded lessons and PR numbers

Role: coder. Model: GPT-6.2 Sol, medium. Branch `feat/shared-core-4b`.
Read `AGENTS.md`, then `docs/learning/expertise/codex.md`. Do only the items below.

## 1. A reworded lesson needs evidence (owner, 13 Dec)

Cause: a 4b.2 run reworded an existing lesson while tagging it, despite the brief.

* In `scripts/lesson_evidence.py`, any change to the wording of an existing lesson in `docs/LESSONS.md` (date,
  event or next action, tagged before or not, including merging one into another) is a material revision. It
  passes only with verified `evidence=`. A `reason` with `next-review` is NOT enough. It fails both closeout
  and the gate.
* Only appending or changing tags is not rewording; the existing tag rules still apply to it.
* Tests: a reworded untagged line with a dated reason fails; the same with verified evidence passes; adding
  only tags to an old line keeps today's result; a reworded tagged line with only a reason fails.
* Add "never reword existing lessons" to `shared_core/roles/coder.md`, and make the coder closeout say "add up
  to three" instead of "merge or add".
* Give lesson `L-20261213-03` its applied landing (`evidence=`, `rev=2`) once the change exists. Change only
  its tags.

## 2. Every usage row carries its PR number (owner, 13 Dec)

* Closeout writes the PR number in each new `docs/USAGE.md` row, one row per PR. When the PR doesn't exist yet,
  the number is added as soon as it does, on the same PR branch. Say this in both closeout sources.
* `scripts/harvest_check.py` prints an `ERROR` line for a usage row dated 2026-12-13 or later with no PR
  number. Older rows stay as they are.
* Test it: a new row without a number is reported; with one it is used by the PR trend.

## Tests and files

Put new tests in `checks/proposed/shared_core/test_gate_lessons.py` or `test_harvest_signals.py`. Don't edit
`test_lesson_evidence.py`: it is locked on another branch. Regenerate with
`scripts/generate_core.py --write --root .`; keep the closeout prompt under 2,900 characters.

## Checks (required)

* `/opt/checks/bin/python -m pytest` on `checks/proposed/shared_core` and `checks/locked/shared_core`, under
  `timeout`.
* `/opt/checks/bin/ruff check --no-cache` and `ruff format --check` on the Python files you changed.
* Mutate the new conditions one at a time; report killed and survived.

A run without pytest AND Ruff results from `/opt/checks` counts as a failure.

## Limits

* `usage.py` on 13 Dec after PR #55: 5-hour window 48% left (52% used), week 79% left.
  `runs/usage/latest.json` isn't available in the clone; don't stop for that.
* Under 30% of the 5-hour window left: stop and say so.
* No network, no uv, pip or docker. Don't commit. Never read `.env`. Don't touch `checks/locked/`, `.claude/`
  or `.vibe/`. No new dependencies. LF newlines. No AI attribution.
* Any `scripts/gate.py` change: list every changed line; nothing may be weakened.

## Report

`git diff --stat`, test and Ruff results, mutation score, prompt length, anything off this brief. Keep it short.
