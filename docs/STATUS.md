# STATUS

Updated 2026-12-05 (end of session).

## Done
- Weeks 1 and the nightly, pilot 1, fences, approvals and relayed OKs: PRs #3–#13 merged. Week 2 plan: PR #15 merged (Task 0 before item 6; Codex codes, Vibe reviews, Claude gates).
- PR #16 merged (5 Dec): MVP items 4–5. Passkey login (PC-token enrol, 30-day cookie, fresh check, recovery codes, re-enrol, wipe, lockout, `auth_event`), run folders, SQLAlchemy tables + Alembic 0001. 323 tests; 6 files locked in `checks/locked/{auth,runs}/`.
- Nightly task starts hidden (`scripts/nightly_review_hidden.vbs`); first hidden run 6 Dec 02:00.

## Where things are
- `master` at PR #16; branch `chore/end-session-5dec` (this update). Worktree `C:\Worktrees\ArgusWatch-week2-login` can be removed.

## Next step
1. PR (b) Task 0: OpenAI terms row (the user's 5 Dec answer: consumer terms accepted for private code, training off, no Codex Cloud, ~30-day retention), safety rule 15, DECISIONS row; Codex CLI in the worker; fence test; hook patch.
2. PR (c) MCP server (pilot 2: Codex writes the spec and codes item 6); PR (d) limits + `api` service, `PgRunStore`, the integration test in the container (item 7 repo lock = Claude-only baseline).

## Open questions
- agy login method: week 3. A new folder under `C:\Projects` needs its own env-mask line.
- Later: a model on/off flag on `Review`; known hook gaps (UNC/`subst` paths, `C:/Worktrees/…` only, `ARGUS_WORKTREES`, mkdir timing).
- Hook patch (Task 0): "Vibe" in a commit message, heredoc or grep pattern is read as a `vibe` command (workaround `git commit -F`); allow rule for the locked-folder `mkdir` (refused by the permission check on 5 Dec; fenced: patch + Copy-Item).
- Format: 4 old unformatted files (`scripts/nightly_review.py`; `checks/locked/nightly/test_nightly_review.py` via proposed + `git mv -f`; `.claude/hooks/guard_paths.py`, `.claude/helpers/github_mcp_headers.py` fenced).
- Check gate: run `ruff check --no-cache` (the cache hid a lint error until a test moved to `checks/locked/`).
- Nightly: cap model findings at medium; high only from fixed checks.
- A Windows "open this .py with?" dialog appeared on 5 Dec; session commands all used `uv run`; still to check: the hook's `python` call, the Vibe runs, the hidden launcher.
- PR #16 known limits: login lockout per path (not per client), run-folder writes from one process, `wipe` without the passkey lock, no directory fsync.

## Waiting for the user
- OK to push `chore/end-session-5dec` and open its PR.
- Check `runs/nightly/last_run.log` after the 6 Dec 02:00 hidden run.
