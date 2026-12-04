# STATUS

Updated 2026-12-04, end of session.

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, #5 and #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing). Plan synced (PR #6, #7).
- Pilot 1 (PR #8, merged): coverage line under "## Result" in the nightly report, from a Codex spec. Verdict (user): passed on quality; usage "unverified".
- Worktree fence (PR #9, merged): the guard hook and deny rules also fence `checks/locked/`, `.claude/` and `.vibe/` in worktrees under `C:\Worktrees`; tests are locked from a worktree with `git -C C:/Worktrees/<name> mv [-f] …` after the user's own OK naming the file; `git diff --output=` no longer counts as read-only. Run summaries get a `## Usage` block (AGENTS.md rule 9). 136 tests pass.
- `docs/LESSONS.md` started; plan synced with the 4 Dec export (v2 points 13–16). PR #10, merged.
- Locked-folder mkdir (this branch): the guard hook allows one exact `mkdir checks/locked/<name>` (or the same inside a worktree) for a new subfolder; every `git mv [-f]` into `checks/locked/` moves one existing ASCII-named file, never a folder. One Vibe review, one fix round. `test_guard_mkdir.py` (46) locked; `test_guard_worktrees.py` replaced.
- Editable commands (this branch): Claude Code may edit `.claude/commands/**` with the file tools (project and worktrees); settings, hooks, helpers, `.vibe/` and `checks/locked/` stay fenced; the shell still only reads `.claude/`. `/end-session` now pushes its changes to the open PR's branch. `test_guard_commands.py` (53) locked; `test_guard_worktrees.py` (49) replaced. 236 tests pass.
- Approval rule (AGENTS.md rule 14): one question listing exact files/commands; the user's "yes" covers the list and every following step, except a new decision, a test failure, a Vibe finding above low, or a Copy-Item.

## Where things are
- Branch `chore/locked-mkdir`, from master after PR #10; not pushed yet. No open PRs.

## Next step
1. The user's OKs to lock `test_guard_commands.py` (git mv) and `test_guard_worktrees.py` (git mv -f); push and open the PR; `/end-session` on this branch, pushed to the same PR; the user merges.
2. Week 2, per `docs/PLAN.md` "MVP plan"; measure one comparable task without a spec as the usage baseline (v2 point 15).

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`.
- Later: a real model on/off flag on `Review` (Vibe's pilot review, finding 3).
- Known guard-hook gaps, left as is: UNC admin share or `subst` drive paths; worktree move accepts only `C:/Worktrees/…`; `ARGUS_WORKTREES` if set in Claude Code's own environment.

## Waiting for the user
- OK to lock `test_guard_commands.py` (new) and `test_guard_worktrees.py` (changed); then push and PR.
