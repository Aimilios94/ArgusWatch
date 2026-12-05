# LESSONS

One line per lesson: date · what happened · what to do next time. Written by `/end-session` (at most 3 per session, merged rather than repeated, under 60 lines).

- 2026-12-04 · Pilot 1's Codex spec missed an acceptance case (a pytest exit code other than 0, 1 or 5) · spec prompts ask for one acceptance case per row of the decision table.
- 2026-12-04 · The approved `git mv` into a new `checks/locked/hooks/` failed: `git mv` does not create the target folder · when a test goes to a new `checks/locked/` subfolder, create it first with the one allowed `mkdir checks/locked/<name>` before asking for the lock OK, so the exact approved `git mv` works (never move a folder).
- 2026-12-04 · Two guard-hook changes (single-file locks, editable commands) each broke the locked worktree test, found only in the mirror run · before proposing a hook change, run the locked hook tests against the patched hook and list any needed `git mv -f` in the same approval question.
- 2026-12-05 · The guard hook blocked a `git commit -m` because the message said "Vibe", and it treats the word as a `vibe` command; `ruff format --check` also flags 4 old unformatted files (from before week 2) · write commit messages to a scratchpad file and commit with `git commit -F <file>`; don't read the format warning as this branch's fault (both fixes are listed in STATUS).
