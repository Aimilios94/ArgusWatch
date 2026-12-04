# STATUS

Updated 2026-12-04, end of session.

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, #5 and #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing). Plan synced (PR #6, #7).
- Pilot 1 (PR #8, merged): coverage line under "## Result" in the nightly report, from a Codex spec. Verdict (user): passed on quality; usage "unverified".
- Worktree fence (PR #9, merged): the guard hook and deny rules also fence `checks/locked/`, `.claude/` and `.vibe/` in worktrees under `C:\Worktrees`; tests are locked from a worktree with `git -C C:/Worktrees/<name> mv [-f] …` after the user's own OK naming the file; `git diff --output=` no longer counts as read-only. Run summaries get a `## Usage` block (AGENTS.md rule 9). 136 tests pass.
- `docs/LESSONS.md` started (2 lessons).

## Where things are
- Branch `chore/end-session-4dec` (this end-of-session commit), from master after PR #9. No open PRs.

## Next step
1. The user merges the end-session branch.
2. Week 2, per `docs/PLAN.md` "MVP plan".

## Open questions
- Who creates a new `checks/locked/<sub>/` folder before a lock: the hook blocks Claude Code from making it. Options: the user runs one `New-Item` when asked; or the hook allows the exact `mkdir checks/locked/<name>` (a fence change); or the whole proposed folder is moved when it holds only the approved file (done for PR #9).
- `docs/PLAN.md` still says run `summary.md` is 5 lines with a cost line ("Run folder layout", Layer 2, item 5, MVP done list); AGENTS.md rule 9 now uses 4 lines + `## Usage` for build runs. Does the app's run folder follow too?
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`.
- Later: a real model on/off flag on `Review` (Vibe's pilot review, finding 3).
- Known guard-hook gaps, left as is: UNC admin share or `subst` drive paths; worktree move accepts only `C:/Worktrees/…`; `ARGUS_WORKTREES` if set in Claude Code's own environment.

## Waiting for the user
- Send the 4 Dec DECISIONS rows to the planning chat, then re-export the online plan to `docs/PLAN.online.md` (v2 point 13 comes with it).
