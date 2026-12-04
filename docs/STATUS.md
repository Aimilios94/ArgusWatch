# STATUS

Updated 2026-12-04, end of session.

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, #5 and #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing). Plan synced (PR #6, #7, #10).
- Pilot 1 (PR #8, merged): coverage line in the nightly report, from a Codex spec. Verdict (user): passed on quality; usage "unverified".
- Worktree fence (PR #9, merged): hook and deny rules fence `checks/locked/`, `.claude/` and `.vibe/` in worktrees under `C:\Worktrees`; lock from a worktree with `git -C C:/Worktrees/<name> mv [-f] …`; `--output` is never read-only. Run summaries: 4 lines + `## Usage`.
- PR #11 (open): one exact `mkdir checks/locked/<name>` (also in a worktree); single-file locks only; Claude Code may edit `.claude/commands/**` (settings, hooks, helpers, `.vibe/`, `checks/locked/` stay fenced); `/end-session` pushes to the open PR; AGENTS.md rule 14 (one approval question, a yes covers the listed steps). Hook tests locked in `checks/locked/hooks/` (148 cases); 236 tests pass.

## Where things are
- Branch `chore/locked-mkdir` (pushed), from master after PR #10. Open PRs: #11.

## Next step
1. The user merges PR #11.
2. Week 2, per `docs/PLAN.md` "MVP plan"; measure one comparable task without a spec as the usage baseline (v2 point 15).

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`.
- Later: a real model on/off flag on `Review` (Vibe's pilot review, finding 3).
- Known guard-hook gaps, left as is: UNC admin share or `subst` drive paths; worktree commands accept only `C:/Worktrees/…`; `ARGUS_WORKTREES` if set in Claude Code's own environment; the hook can't enforce mkdir-just-before-git-mv.
- `docs/PLAN.md` doesn't yet have editable commands or AGENTS.md rule 14 (see the DECISIONS rows).

## Waiting for the user
- Merge PR #11.
- Send the new DECISIONS rows (editable commands, approval rule 14) to the planning chat, then re-export the plan to `docs/PLAN.online.md`.
