# Retired learning

Approved retirements. Original text is kept as historical data.

Use `scripts/learning_review.py --source <path> --anchor <id-or-anchor> --start <line> --end <line> --reason <reason> --approval <approval-id>` to preview a retirement. The approval row names the source and anchor in the owner's recorded words. Add `--superseded-by <id>` when applicable. Use `--write` for the approved change and review the removal and archive entry together.
RETIRED 2026-12-13: applied in the shared coder role | source=docs/LESSONS.md | id=acceptance | approval=A-lessons-20261213 | - 2026-12-04 · Pilot 1's Codex spec missed an acceptance case (a pytest exit code other than 0, 1 or 5) · spec prompts ask for one acceptance case per row of the decision table.
RETIRED 2026-12-13: applied in AGENTS rule 2 | source=docs/LESSONS.md | id=subfolder | approval=A-lessons-20261213 | - 2026-12-04 · The approved `git mv` into a new `checks/locked/hooks/` failed: `git mv` does not create the target folder · when a test goes to a new `checks/locked/` subfolder, create it first with the one allowed `mkdir checks/locked/<name>` before asking for the lock OK, so the exact approved `git mv` works (never move a folder).
