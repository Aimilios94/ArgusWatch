# Skill candidates

Procedures repeated often enough to become a skill or script.
Written by Claude Code; `/end-session` bumps counts (at most 3 lines per session).
At a count of 3 the status is "draft due"; a draft needs the user's approval. Cap: 150 lines.

| Procedure | Count | Status |
|-----------|-------|--------|
| Vibe review run (worktree, prompt file, output dir, cleanup) | 31 | draft due |
| Codex run in the codex container (flags, report, usage) | 43 | draft due |
| Clone sync both ways (fetch + merge --ff-only) | 31 | draft due |
| Proposed to lock (script copy, diff, Vibe, git mv, commit) | 14 | draft due |
| Container + Windows gate | 5 | replaced by `scripts/gate` (item 4) |
| STATUS resume-point commit | 10 | draft due |
| Host-safety scan | 1 | watching |
| Fetch branch into clone, worker review, gate for a PR | 10 | drafted as `/review-gate` (`.claude/commands/review-gate.md`, 10 Dec, owner OK); uses tracked in `docs/learning/skills.md`; revert: delete the command file and its rows |
| Host mutation re-check of Codex survivors (one mutation, pytest -k, restore) | 1 | watching |
| Owner install rehearsal on a temporary clone (dry run, apply, restore, refusals) | 5 | draft due |
