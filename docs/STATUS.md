# STATUS

Updated 2026-12-04.

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, #5 and #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing). Plan synced (PR #6, #7, #10).
- Pilot 1 (PR #8, merged): coverage line in the nightly report, from a Codex spec. Verdict (user): passed on quality; usage "unverified".
- Worktree fence (PR #9, merged): hook and deny rules fence `checks/locked/`, `.claude/` and `.vibe/` in worktrees under `C:\Worktrees`; lock from a worktree with `git -C C:/Worktrees/<name> mv [-f] …`. Run summaries: 4 lines + `## Usage`.
- PR #11 (merged): one exact `mkdir checks/locked/<name>`; single-file locks only; Claude Code may edit `.claude/commands/**`; `/end-session` pushes to the open PR; AGENTS.md rule 14 (one approval question, a yes covers the steps). 236 tests pass.
- PR #12 (merged): `docs/PLAN.md` is the only master plan (no export, no sync); any rule change updates it in the same PR.
- Relayed approvals (this branch): Dot may relay the user's yes as an exact quote; it counts as the user's own and covers exactly the listed steps, including locks, `DECISIONS.md` rows, push and PR. Merges are never relayed (AGENTS.md rules 12, 14; PLAN v2 points 2, 12, 17).

## Where things are
- Branch `chore/relayed-approvals`, from master after PR #12. Open PRs: relayed approvals.

## Next step
1. The user merges the relayed-approvals PR on GitHub.
2. Week 2, per `docs/PLAN.md` "MVP plan"; measure one comparable task without a spec as the usage baseline (v2 point 15).

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`.
- Later: a real model on/off flag on `Review` (Vibe's pilot review, finding 3).
- Known guard-hook gaps, left as is: UNC admin share or `subst` drive paths; worktree commands accept only `C:/Worktrees/…`; `ARGUS_WORKTREES` if set in Claude Code's own environment; the hook can't enforce mkdir-just-before-git-mv.

## Waiting for the user
- Merge the relayed-approvals PR.
