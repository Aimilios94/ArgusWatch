# STATUS

Updated 2026-12-04 (pilot 1).

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, PR #5 and PR #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing). The guard hook allows the exact `git mv -f`; the user no longer copies locked files by hand.
- Plan synced (PR #6, and the workflow v2 points 11–12 export in PR #7). `/end-session` writes `docs/LESSONS.md` (step 3).
- Pilot 1 (this branch, worktree `C:\Worktrees\ArgusWatch-pilot1-coverage`): coverage line under "## Result" in the nightly report, from the Codex spec in `runs/2026-12-04T2010_pilot1-coverage/spec.md`; one fix round used (Vibe's review); its 13 tests locked (88 tests pass). Verdict (user): passed on quality; usage "unverified" (no baseline; this pilot used 12% of a session, 4 weekly points).

## Where things are
- Branch `chore/pilot1-coverage` (pushed), checked out in `C:\Projects\ArgusWatch`; the pilot worktree is removed. Open PRs: pilot 1.

## Next step
1. The user merges the pilot 1 PR.
2. Worktree-fence PR: the guard hook and deny rules also protect `checks/locked/`, `.claude/` and `.vibe/` in worktrees under `C:\Worktrees` (until then Claude Code keeps off them by rule). Also decide how a test is locked from a worktree: the hook allows only a bare `git mv` in the main checkout, so pilot 1's test was locked there.
3. Week 2, per `docs/PLAN.md` "MVP plan".

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`; the live test fails until it has one.
- Later, outside the pilot: a real model on/off flag on `Review` instead of reading the `--no-model` and Ollama notes as text (Vibe's pilot review, finding 3).

## Waiting for the user
- Merge the pilot 1 PR.
- Send the 4 Dec DECISIONS rows (pilot 1, relayed OKs, locked-test flow) to the planning chat; v2 point 13 comes with the next export.
