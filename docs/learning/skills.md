# Skill uses

One row per use of a project command that came from `skill-candidates.md`. Dot's 5-day review reads it.
Review rule: after 5 uses, the builder proposes keep, change or drop. A failure in the same step twice sends
that step back for a fix. Revert a skill by deleting its command file and its rows, and setting its
skill-candidates status back to "draft due". The "Scratch .sh" column shows when the guard-hook fix
(`--allow-locked` on the command line) removes that workaround.

| Date | Skill | Branch | Head | Review rounds | Fix rounds | Accepted findings | Gate | Scratch .sh | Failure (step) | Minutes |
|------|-------|--------|------|---------------|------------|-------------------|------|-------------|----------------|---------|
| 2026-12-10 | /review-gate | chore/skill-review-gate | 12e78a6 | 1 | 0 | 0 (1 low accepted, not a gate accept) | PASS (receipt) | no | none | 5 |
| 2026-12-10 | /review-gate | feat/pr-d-api-runstore | a498846 | 3 | 2 | 0 | PASS (receipt, --allow-locked) | yes (deleted) | Codex mutation baseline hang (TestClient) | n/a |
| 2026-12-13 | /review-gate | chore/step5-pr1 | 8bad608 | 5 | 0 | 0 | PASS | yes (deleted) | none | 70 |
| 2026-12-13 | /review-gate | feat/step5-pr2-launcher | cb6a281 | 5 | 2 | 0 | PASS | yes | one review interrupted, retried | n/a |
| 2026-12-15 | /review-gate | feat/step5-pr3-lock-gate | 8ce589e | 4 | 2 | 0 | PASS | yes (deleted) | helper blocked by the guard hook; sync of the Codex clone missed once | n/a |
