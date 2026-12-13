# Step 4b.1: applied lessons, first part

Role: coder. Model: GPT-6.2 Sol, medium. Branch `feat/shared-core-4b`.
Read `AGENTS.md`, then `docs/learning/expertise/codex.md`, then
`docs/plans/step4_shared_core_design.md` sections 1, 3, 5, 8, 10 and 11.
Do phase 4b.1 only. No harvest or alarm code (that is 4b.2).

## Do, in this order

1. Trim the closeout prompt first. Edit `shared_core/commands/coder/end-session.md` so the rendered
   `docs/prompts/codex/end-session.md` is at most 2,900 characters (now 3,408; hard limit: below 3,500,
   header included). Move detail into pointers. Drop no duty. Keep the start prompt below 3,500 too.
2. Lesson tags (design §5): id, model, scope, type, evidence or reason, next-review for pending changes.
   Default `scope=all`. A model scope needs the owner's recorded words. Keep old untagged lines. Enforce
   only on new or materially revised lessons.
3. Add `shared_core/lessons/applied.md`, register it in the indexes, and add
   `docs/learning/expertise/claude-builder.md` (at most 40 lines and 3,000 characters) with a builder pointer in
   the generated guide and the start command.
4. Add `scripts/lesson_evidence.py` (design §5 points 2 and 3). No model calls, no network, no file access
   chosen by lesson text. Machine-readable output for 4b.2's harvest. An invalid or missing input is an
   error, never a zero count.
5. **Enforcement (owner, 13 Dec).** A new or materially revised lesson with neither a verified applied
   change nor a stated reason with a `next-review` date must make the check FAIL: `lesson_evidence.py`
   exits non-zero and names the lesson id and what is missing. A count or an alarm alone is not enough.
   The same for a missing or invalid date, an expired deferral without a fresh disposition and a false
   claim. In `shared_core/commands/end-session.md` and `commands/coder/end-session.md`, closeout runs the
   check and stops on failure: no closeout commit, push or PR until it passes. Say so in design §5.
6. Builder duties in the command sources: at closeout, classify and tag lessons; at start, review pending
   ones. State the effect on all four roles (AGENTS rule 26).
7. In `shared_core/commands/start-session.md`, replace the `/model` rule with: Sonnet 5.5 medium by
   default, Opus 5.5 medium for design-heavy sessions. Make `docs/PLAN.md` point 20 say the same.
8. In the design, rows 4a.5 and 4b.3: `git mv` for new tests, `git mv -f` only to replace a locked test.
9. Tests: `checks/proposed/shared_core/test_lesson_evidence.py` with `test_each_landing`,
   `test_unapplied` and `test_model_scope` (design §10). Each must be able to fail. `test_unapplied` asserts
   the non-zero exit for each failing case in point 5.
10. Regenerate with `scripts/generate_core.py --write`. Never hand-edit a generated file. Update `MAP.md`,
    `docs/PLAN.md` for the lesson rule, and `docs/learning/seeds.md`.

## Checks (required)

* `/opt/checks/bin/python -m pytest` on your new test, `checks/proposed/shared_core` and
  `checks/locked/shared_core`, under `timeout`.
* `/opt/checks/bin/ruff check --no-cache` and `ruff format --check` on the files you changed.
* Mutate `lesson_evidence.py` one condition at a time; report killed and survived.

A run without pytest AND Ruff results from `/opt/checks` counts as a failure.

## Limits

* Owner reading at 12:21 UTC: 5-hour window 89% left, week 85% left. `runs/usage/latest.json` isn't
  available in the clone; don't stop for that.
* Under 30% of the 5-hour window left: stop and say so.
* No network, no uv, pip or docker. Don't commit. Never read `.env`. Don't touch `checks/locked/`,
  `.claude/` or `.vibe/`. No new dependencies. LF newlines. No AI attribution.
* If the design and a locked test disagree, stop and name the test.

## Report

Files changed with counts from `git diff --stat`; test and Ruff results with where they ran; tests skipped
or left out; mutation score; both prompts' character counts; 5-hour % left; anything that differs from the
design.

## For the builder's 4b.2 brief (not this phase)

Owner, 13 Dec: 4b.2 may change `scripts/gate.py` to record failed core-event writes. Any `gate.py` change
gets the line-by-line "nothing weakened" check from 4a.4 before the builder commits it.
