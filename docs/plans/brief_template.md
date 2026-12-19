# Brief template (builder briefs for Codex, and design briefs)

Every brief starts with the first two sections. Owner, 18 Dec 2026 (lesson L-20261218-02).

## Smallest version that gives the owner the benefit

One paragraph: what the owner gets, and the least that delivers it.

## Left out on purpose

A list of everything this brief does not build, each with the reason. If a later PR will do it, say which.

## Approved behaviour that must not change

Behaviour the owner already approved, and the locked tests that pin it. All existing proposed tests pass unchanged
unless this brief names them (L-20261218-01).

## Locked tests touching the changed files

From the repository root, run `uv run --no-env-file python scripts/brief_locked_table.py docs/plans/your_brief.md`
with your brief's path.
Paste the output here. For each row, fill the last cell with `stays passing` or
`replaced by checks/proposed/<feature>/<test_file.py>`. Keep the generated no-hit line when there are no rows.

## Limits and stop conditions

Word each as "stop only if a locked test expects X to be allowed (or refused)". Check each against the locked tests
before launching.

## Tests, mutation, report

Tests that fail on the old head and pass on the new one; the mutation script and seed (at least 90%); the four-line
summary and `## Usage` block. The summary says whether earlier tests broke (target 0).

## Learning hook (AGENTS rule 15)

What is recorded, how it is measured, who reviews it, how it is reverted. Astra findings and fix rounds are recorded
per PR in `docs/learning/fix-rounds.md`; the 5-day workflow review looks at them; revert this template line if they
do not drop after two reviews.
