# STATUS

Updated 2026-12-05.

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3, #5 and #7 merged (locked folder: approved `git mv` passes, add = high, approved `git mv -f` replacement = low; raw `-z` parsing).
- Pilot 1 (PR #8, merged): coverage line in the nightly report, from a Codex spec. Verdict (user): passed on quality; usage "unverified".
- Worktree fence, locks, approvals, master plan, relayed OKs: PRs #9–#13 merged (AGENTS.md rules 12–14; PLAN v2 points 12–17).
- PR #15 (merged 5 Dec): week 2 plan `docs/plans/week2-fences.md`; Task 0 (Codex setup, fence test, pilot 2) before item 6; roles: Codex codes from item 6, Vibe is the main diff reviewer, Claude plans and runs the check gate (v2 point 18, AGENTS.md rule 11); PC-token re-enrolment and a PC wipe command; gpt/codex as a week 6 candidate.
- Nightly: the 5 Dec 02:00 run was stopped by a Ctrl+C 4 s in; the task now starts hidden through `scripts/nightly_review_hidden.vbs` (set 5 Dec; first hidden run 6 Dec 02:00).

## Where things are
- PR (a) of week 2 (login + run folders, MVP items 4–5) on `feat/week2-login-runs`, worktree `C:\Worktrees\ArgusWatch-week2-login`. 236 tests pass.

## Next step
1. PR (a): proposed tests in `checks/proposed/{auth,runs}/` → Vibe review → user's lock OK → code (Claude) → check gate → Vibe diff review → PR.
2. Then PR (b) Task 0, PR (c) MCP server (pilot 2, Codex), PR (d) limits + `api` service (repo lock = Claude-only baseline).

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`.
- Later: a real model on/off flag on `Review` (Vibe's pilot review, finding 3).
- Known guard-hook gaps, left as is: UNC admin share or `subst` drive paths; worktree commands accept only `C:/Worktrees/…`; `ARGUS_WORKTREES` if set in Claude Code's own environment; the hook can't enforce mkdir-just-before-git-mv.
- Later fix: the guard hook reads the word "Vibe" in a commit message as a `vibe` command (workaround: `git commit -F <file>`); fix with the Task 0 hook patch.
- Later fix: `ruff format --check` flags 4 old unformatted files: `scripts/nightly_review.py` (Claude can fix), `checks/locked/nightly/test_nightly_review.py` (via `checks/proposed/` + `git mv -f` after OK), `.claude/hooks/guard_paths.py` and `.claude/helpers/github_mcp_headers.py` (fenced: patch + the user's Copy-Item).
- Later fix: the guard hook also reads "Vibe" inside a heredoc or a `grep` pattern as a `vibe` command (same Task 0 hook patch).
- Later fix (user, 5 Dec): nightly model findings capped at medium; high only from the fixed checks (the 4 Dec report had 10 model "high" findings, none real).
- Later fix (user, 5 Dec): a Windows "open this .py file with?" dialog popped up during the 5 Dec session. The session's own commands all ran Python through `uv run`; still to check: the hook's `python` call, the Vibe runs, the hidden nightly launcher. Rule to add: always `uv run python`, never a `.py` path as the command.
- Later fix (user, 5 Dec): the locked-folder `mkdir` that PR #11 allows was refused by the session's permission check (the user made `checks/locked/auth` and `runs` by hand); add an allow rule to `.claude/settings.json` (fenced: patch + the user's Copy-Item) so it works without the user next time.
- Later fix: ruff's cache hid an import-sort error in a proposed test until it moved to `checks/locked/`; the check gate should run `ruff check --no-cache`.
- Task 0a (user, 5 Dec): the user accepts OpenAI consumer terms for private ArgusWatch code (training off on the ChatGPT account, no Codex Cloud environments, ~30-day retention, legal holds possible). The Task 0 PR writes the provider terms row, updates safety rule 15 and adds a DECISIONS row.

## Waiting for the user
- Check tonight's `runs/nightly/last_run.log` for the first hidden run.
