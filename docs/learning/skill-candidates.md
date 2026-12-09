# Skill candidates

Procedures repeated often enough to become a skill or script.
Written by Claude Code; `/end-session` bumps counts (at most 3 lines per session).
At a count of 3 the status is "draft due"; a draft needs the user's approval. Cap: 150 lines.

| Procedure | Count | Status |
|-----------|-------|--------|
| Vibe review run (worktree, prompt file, output dir, cleanup) | 16 | draft due |
| Codex run in the codex container (flags, report, usage) | 23 | draft due |
| Clone sync both ways (fetch + merge --ff-only) | 23 | draft due |
| Proposed to lock (script copy, diff, Vibe, git mv -f, commit) | 10 | draft due |
| Container + Windows gate | 5 | replaced by `scripts/gate` (item 4) |
| STATUS resume-point commit | 10 | draft due |
| Host-safety scan | 1 | watching |
| Fetch branch into clone, worker review, gate for a PR | 5 | draft due, owner OK 9 Dec: write it after T3's prose follow-up lands (the steps change); its tracking hook records uses, review/fix rounds per use, failures, and the revert (delete the skill file) |
