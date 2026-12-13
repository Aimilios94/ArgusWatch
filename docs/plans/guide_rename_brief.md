# Guide rename brief (Codex, GPT-6.2 Sol medium)

Work in `/worktrees/codex`, branch `chore/guide-rename` (from master). No host access, no push. The builder commits.

## Why
Windows ignores case, so Claude Code auto-loads `docs/learning/expertise/claude.md` as a `CLAUDE.md`. Separately, git can move a new file by guessing a directory rename, which once would have moved proposed tests into `checks/locked/`.

## Do
1. Rename `docs/learning/expertise/claude.md` to `docs/learning/expertise/claude-builder.md` with `git mv` semantics (content unchanged). Update every pointer: the guide set in `scripts/lesson_evidence.py`, `shared_core/` sources (command, disclosure, lessons index, builder role), and the plans under `docs/plans/` that name it. Do not touch `.claude/`; the builder updates that pointer.
2. New test `checks/proposed/shared_core/test_guide_names.py`: no file anywhere under `docs/` is named `claude.md` or `agents.md`, in any letter case. It must fail on the old layout.
3. `scripts/github_base.py`: `refresh` sets `merge.directoryRenames` to `false` in main, gate and the Codex clone, before anything else can fail after the directory is confirmed usable. New test `checks/proposed/shared_core/test_merge_renames.py` with real temporary repositories: the setting is present in all three after `refresh`, and a merge that would otherwise move a new file into a renamed directory leaves it where it was added.
4. Append exactly this to the end of rule 11 in `shared_core/rules/agents.md`:
   "Merges and rebases run with directory-rename detection off (`merge.directoryRenames=false`, set by `scripts/github_base.py` in main, gate and the Codex clone, so git never guesses a file into a locked folder); before keeping a merge or rebase, check that no file landed in `checks/locked/` that the change did not intend (the gate fails any locked change without approval)."
5. In `docs/PLAN.md`, at the point that states the single comparison base, append the same sentence, followed by: "Surfaces: Claude Code and Codex get the setting in all three checkouts and their worktrees; Vibe and Dot run no merges. Measured by locked-check failures after a merge; reviewed in Dot's 5-day review; revert by removing the setting from the script." Add one row for it to `docs/learning/seeds.md`.
6. Proposed copies, changing only the guide path: `checks/locked/shared_core/test_generation.py` and `checks/locked/shared_core/test_lesson_evidence.py` to the same names under `checks/proposed/shared_core/`. No assertion, name or other line changes. Keep their line endings.
7. Regenerate with `python scripts/generate_core.py --write --root .`, then `--check`.
8. Never write under `checks/locked/`. Never weaken or edit a test to make it pass.

## Mutation check (required, one change at a time)
For each of the four proposed test files, mutate the code or layout it covers and report killed or survived: for the two copies, mutate the guide handling in `lesson_evidence.py` and the generator inputs for the guide (including putting the old name back); for the two new tests, mutate the rename, the case matching and the git setting. State any survivor and whether it is equivalent. Restore every mutation.

## Verify
Run with the tools in `/opt/checks`: pytest on the proposed tests, on the default suite that runs in the container, and Ruff check and format check. Report the counts. The locked copies of the two changed tests are expected to fail after the rename where they name the old path; list those failures and nothing else should fail. A run without pytest and Ruff results counts as a failure.

## Limits
At 15:35 UTC the Codex 5-hour window was 67% used and the week 23% used; the usage file is not in the clone. Stop and report rather than widen scope.
