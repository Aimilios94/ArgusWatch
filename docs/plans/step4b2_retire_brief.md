# Step 4b.2: retired lessons, and a separate test file

Role: coder. Model: GPT-6.2 Sol, medium. Branch `feat/shared-core-4b`.
Read `AGENTS.md`, then `docs/learning/expertise/codex.md`. Do only the items below. Keep the diff small: the
whole branch must still fit the review limit.

## 1. A removed lesson needs a retire record (owner, 13 Dec)

Cause: a removed lesson plus an added one is now treated as a possible rewording, so pruning at the 60-line
cap forces evidence onto an unrelated new lesson. Don't use text similarity.

* A removed lesson is retired, not reworded, only if `docs/learning/retired.md` gains, in the same change, a
  matching `RETIRED <date>: <reason>` record in the retire flow's format (design §6, the original text kept).
* A lesson that disappears with no such record, while another lesson is added or changed, counts as rewording
  and needs verified evidence. A record that already existed before the change, or whose text doesn't match,
  doesn't count.
* Tests: retired with a record passes with a new dated-reason lesson; removed with no record fails it; an old
  or non-matching record fails; pruning at the 60-line cap (several retired, new ones added) passes.
* Existing rules stay: e.g. removing a pending lesson without a disposition still fails.

## 2. Move the new cases out of the locked test (owner, 13 Dec)

`checks/proposed/shared_core/test_lesson_evidence.py` is already locked on master.

* Restore that file to exactly its content at commit `6c4b1e8`.
* Put the cases added since then, unchanged, in `checks/proposed/shared_core/test_lesson_closeout.py`, with
  item 1's tests if they belong there. Copy the helpers they need; don't import from the other test file. It
  must pass from `checks/locked/shared_core/` too.
* The restored file must pass against the current code. If any of its assertions fails, stop and name it.

## Checks (required)

* `/opt/checks/bin/python -m pytest` on `checks/proposed/shared_core` and `checks/locked/shared_core`, under
  `timeout`.
* `/opt/checks/bin/ruff check --no-cache` and `ruff format --check` on the Python files you changed.
* Mutate the new retire conditions one at a time; report killed and survived.

A run without pytest AND Ruff results from `/opt/checks` counts as a failure.

## Limits

* `usage.py` on 13 Dec: 5-hour window 43% left (57% used), week 78% left. `runs/usage/latest.json` isn't
  available in the clone; don't stop for that.
* Under 30% of the 5-hour window left: stop and say so.
* No network, no uv, pip or docker. Don't commit. Never read `.env`. Don't touch `checks/locked/`, `.claude/`
  or `.vibe/`. No new dependencies. LF newlines. No AI attribution. Don't reword existing lessons.
* Any `scripts/gate.py` change: list every changed line; nothing may be weakened.

## Report

`git diff --stat`, test and Ruff results, mutation score, moved case names, anything off this brief. Keep it
short.
