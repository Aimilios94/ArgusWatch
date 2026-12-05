# STATUS

Updated 2026-12-05 (end of the Task 0 session).

## Done
- Weeks 1 and the nightly, pilot 1, fences, approvals, relayed OKs: PRs #3–#13 merged. Week 2 plan: PR #15. PR (a) login + run folders: PR #16. End of session 5 Dec (morning): PR #17.
- PR #18 open (feat/task0-codex-setup), Task 0: Codex 0.174.0 in its own `codex` container (Docker's default seccomp + six namespace calls; mounts only `C:\Worktrees\ArgusWatch-codex` and the codex folder of cli-auth); root-owned requirements (read-only/workspace-write only, file login, no MCP, no web search, `.env` and `auth.json` unreadable); OpenAI terms row (build only, rule 15 unchanged); hook patch (Codex bypass flags, "Vibe" mentions, Vibe findings 1–3); 3 test files locked (`checks/locked/codex/`, `hooks/test_guard_cli_calls.py`); 439 tests; one hostile Codex run stayed inside the fence. The user is logged in to Codex in the container.
- Clone `C:\Worktrees\ArgusWatch-codex` on `master` (7a66db9), no remote. Merged `chore/*` branches deleted.

## Where things are
- Branch `feat/task0-codex-setup`, PR #18 open, waiting for the user's merge.

## Next step
1. PR (c) MCP server, pilot 2: update the clone to master (`git -C C:/Worktrees/ArgusWatch-codex fetch C:/Projects/ArgusWatch master`), build its `.venv` before each Codex run (no network in the sandbox), set git `safe.directory` for `/worktrees/codex` in the codex image; Codex writes the item 6 spec (read-only), then codes item 6 (workspace-write); Vibe reviews spec and diff; Claude runs the check gate.
2. PR (d) limits + `api` service, `PgRunStore`, integration test in the container (item 7 = Claude-only baseline).

## Open questions
- Hook gap (low, Vibe re-check): a quoted or wrapped shell after a pipe (`| "sh"`, `| env sh`) keeps the mention-only exemption. Patch + Copy-Item later.
- Locked-folder `mkdir` is refused by Claude Code's permission check (the user makes the folder by hand); an allow rule needs a settings change (fenced).
- Week 3: a queue consumer in the codex container for coding runs; agy login method; a new folder under `C:\Projects` needs its own env-mask line.
- Format: 4 old unformatted files (`scripts/nightly_review.py`; `checks/locked/nightly/test_nightly_review.py` via proposed + `git mv -f`; `.claude/hooks/guard_paths.py`, `.claude/helpers/github_mcp_headers.py` fenced).
- Nightly: cap model findings at medium; the 2026-12-04 report's findings 1–3 are accepted history (3 Dec, before the git mv rule), 4–13 model noise.
- Windows "open this .py with?" dialog (5 Dec): still to check the hook's `python` call, the Vibe runs, the hidden launcher.
- PR #16 known limits: login lockout per path, run-folder writes from one process, `wipe` without the passkey lock, no directory fsync.

## Waiting for the user
- Merge PR #18 on GitHub.
- Check `runs/nightly/last_run.log` after the 6 Dec 02:00 hidden run.
