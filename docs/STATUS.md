# STATUS

Updated 2026-12-02 by /end-session.

## Done
- Build steps 0–3 merged into `master` (PR #2 context files and fences, then PR #1 nightly review, option C, guard hook v4).
- Week 1 plan approved with the user's 8 answers: `docs/plans/week1-foundation.md`.
- 76 proposed tests for MVP items 1–3 in `checks/proposed/{stack,worker,boot}/`. Vibe reviewed them; 40 static tests pass on a sample compose file; 26 broken variants are all caught; all 6 host checks pass on the PC.
- Decisions recorded: Docker Desktop's own sign-in start, Tailscale unattended, Postgres 17 + pgvector and Redis 8 pinned, every repo's `.env` hidden in the worker, tmpfs home with only the CLI login folders on `cli-auth`.
- `/start-session` and `/end-session` project commands.

## Where things are
- Branch `feat/week1-foundation` (pushed); no PR yet. The checkout is left on `master` for the 02:00 nightly review.
- Open PRs: none.

## Next step
1. The user checks the proposed tests and gives the OK to lock them.
2. `git mv` them from `checks/proposed/` into the locked folder, then commit.
3. Build week 1 on `feat/week1-foundation` in the plan's order: `pyproject.toml`, compose stack, researcher card, worker image, MAP/AGENTS/DECISIONS.
4. Vibe reviews the diff; open the PR with the user's OK.

## Open questions
- None. agy's settings and login folder are found at build time, then get their own proposed tests.

## Waiting for the user
- OK to move the 76 tests into the locked folder (planned for 3 Dec).
