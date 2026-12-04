# STATUS

Updated 2026-12-04 (worktree fence).

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, PR #5 and PR #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing). The guard hook allows the exact `git mv -f`; the user no longer copies locked files by hand.
- Plan synced (PR #6, and the workflow v2 points 11–12 export in PR #7). `/end-session` writes `docs/LESSONS.md` (step 3).
- Pilot 1 (PR #8, merged): coverage line under "## Result" in the nightly report, from the Codex spec in `runs/2026-12-04T2010_pilot1-coverage/spec.md`; one fix round used (Vibe's review); its 13 tests locked (88 tests pass). Verdict (user): passed on quality; usage "unverified" (no baseline; this pilot used 12% of a session, 4 weekly points).
- Worktree fence (this branch): the guard hook and deny rules also fence `checks/locked/`, `.claude/` and `.vibe/` in worktrees under `C:\Worktrees`; a test is locked from a worktree with `git -C C:/Worktrees/<name> mv [-f] …` after the user's own OK naming the file. Run summaries get a `## Usage` block (AGENTS.md rule 9). One fix round (Vibe findings 1, 3, 4, and `git diff --output=` that could write a locked file). Test locked in `checks/locked/hooks/` (48 cases); 136 tests pass.

## Where things are
- Branch `chore/worktree-fence` (pushed), checked out in `C:\Projects\ArgusWatch`. Open PRs: worktree fence.

## Next step
1. The user merges the worktree-fence PR.
2. Week 2, per `docs/PLAN.md` "MVP plan".

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`; the live test fails until it has one.
- Later, outside the pilot: a real model on/off flag on `Review` instead of reading the `--no-model` and Ollama notes as text (Vibe's pilot review, finding 3).
- Known gaps in the guard hook, left as is: a UNC admin share or a `subst` drive can reach a fenced folder by another path; the worktree move accepts only the `C:/Worktrees/…` spelling; `ARGUS_WORKTREES` would move the worktree root if set in Claude Code's own environment.

## Waiting for the user
- Merge the worktree-fence PR; give the Claude usage after this task for its run summary.
- At the next `/end-session`: create `docs/LESSONS.md` with "spec prompts ask for one acceptance case per row of the decision table".
- Send the 4 Dec DECISIONS rows (pilot 1, relayed OKs, locked-test flow) to the planning chat; v2 point 13 comes with the next export.
