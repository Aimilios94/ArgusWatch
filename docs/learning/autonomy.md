# Autonomy log

AGENTS rule 28. One row per step; `asked` or `alone`. Cap: 150 lines.

| Date | PR | Step | How | Problem |
|------|----|------|-----|---------|
| 2026-12-13 | #56 | Fix round on the guard test (asked before the rule started) | asked | none |
| 2026-12-13 | #56 | Commit the owner's installed files, six lock moves, lock commit, review | asked | none |
| 2026-12-13 | #56 | Host test rerun on the locked head | alone | none |
| 2026-12-13 | #56 | Reword the pending lesson's reason inside the lock commit | alone | none |
| 2026-12-13 | #56 | Push by sha and open the PR | asked | none |
| 2026-12-13 | records | Records worktree, log rows and the rule text | alone | none |
| 2026-12-13 | 4b (no number yet) | Merge of master into the step 4b branch in the Codex clone (asked); 4b.3 Codex run (alone) | asked and alone | none |
| 2026-12-13 | 4b (no number yet) | Codex fix round 1, commits, review, host checks, rehearsal | alone | none |
| 2026-12-13 | 4b (no number yet) | Lock moves and second fix round (asked); review and host checks | asked and alone | rehearsal missed the lesson check |
| 2026-12-13 | #57 | Push by sha and open the PR | asked | none |
| 2026-12-13 | records | Fix-round rule, its log and the stale texts it replaced | alone | none |
| 2026-12-13 | records | Merge master, repoint L-04, review and gate | asked | none |
| 2026-12-13 | #58 | Push by sha and open the PR | asked | none |
| 2026-12-13 | #58 | Remove the records worktree, detach main | asked | none |
| 2026-12-13 | closeout | Closeout branch, records, local commit | alone | none |
| 2026-12-13 | #60, #61 | Branches, local commits, Codex launches, reviews, rehearsals, two low fixes | alone | none |
| 2026-12-13 | #62 | Start of PR 2 (branch, brief, Codex launch) | asked | not needed under rule 28; owner said so |
| 2026-12-13 | #62 | Launches, commits, reviews, live rehearsals, mutation check, fix round 1, a throwaway clone branch | alone | none |
| 2026-12-15 | #64 | Branch, brief, Codex launches, fix round 1, mutation check, commits and fetch by git, Vibe reviews, discard of a stuck launcher attempt | alone | the launcher blocked on a refused attempt; a copy of Codex files into main was refused by the check (corrected: commit in the clone, fetch) |
| 2026-12-15 | #64 | Fix round 2, lock, owner install, gate with --allow-locked, push and PR | asked | none |

## Owner minutes per PR

| PR | Minutes |
|----|---------|
| #56 | about 100 |
| #57 | about 150 |
| #54 | about 120 |
| #55 | about 60 |
| #58 | about 20 |
| #60 | about 45 |
| #61 | about 30 |
| #62 | about 15 (about 120 for #60 to #62 and the closeout) |
| #64 | about 90 |
| 2026-12-16 | #68 | Discard the old interrupted attempt, launch Codex, commit its work, two Vibe reviews | alone | none |
| 2026-12-16 | #68 | `approved_gate.py prepare` (the guard refused the builder; the owner ran it) | asked | none |
| 2026-12-16 | #68 | Lock moves, gate, push and PR | asked | none |
| 2026-12-17 | #70 | DECISIONS row, lock moves, command install, gate, accepted finding, push and PR | asked | none |
| 2026-12-17 | Hook round 4 | Delete three merged branches, rebase, two Codex runs, commit, Vibe review, own mutation check | alone | none |
| 2026-12-17 | hook two fixes | Night run: Codex run, commit, reviews, tests, mutation, Astra check, drop on failure | alone (rule set by the owner beforehand) | none |
| 2026-12-17 | #72 | Records, rule change, review and gate overnight (alone); push and PR (asked) | asked and alone | generated file edited directly, caught by review |
| 2026-12-18 | Session state PR 1 | Branch, briefs, 4 Codex runs, mutation check, review retry, Astra launch, local commits, STATUS (alone); fix round 2 (asked) | alone and asked | first brief stopped Codex on a locked page snapshot (my wording) |
| 2026-12-18 | #77 harvest archive | Vibe review, gate, Codex launch, commit in the clone, dropping Codex's record edits from the code commit, rebase after master moved (alone); both push questions (asked) | alone and asked | none |
| 2026-12-18 | #78 quick check | fix round 1 brief and launch, rebase of the coder branch, Vibe, gate, real run, push and PR after the owner's standing OK (alone); push scope (asked) | alone and asked | first launch refused after master moved; fixed by a rebase |
| 2026-12-19 | Nightly fix and #81 | Codex launches and relaunch, commit in the clone, review, gate, rehearsal in a temp copy, push and PR #81 after the owner's standing OK, brief rewording after each stop (alone) | alone | two briefs stopped Codex on wrong stop lines (my wording); a same-name relaunch was a no-op |
