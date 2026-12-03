# STATUS

Updated 2026-12-03 (session start).

## Done
- Build steps 0–3 merged into `master` (PR #2 context files and fences, then PR #1 nightly review, option C, guard hook v4).
- Week 1 plan approved with the user's 8 answers: `docs/plans/week1-foundation.md`.
- 76 tests for MVP items 1–3 locked on 3 Dec with the user's OK: `checks/locked/{stack,worker,boot}/`. Vibe reviewed them; 40 static tests pass on a sample compose file; 26 broken variants are all caught; all 6 host checks pass on the PC.
- Decisions recorded: Docker Desktop's own sign-in start, Tailscale unattended, Postgres 17 + pgvector and Redis 8 pinned, every repo's `.env` hidden in the worker, tmpfs home with only the CLI login folders on `cli-auth`.
- `/start-session` and `/end-session` project commands.

## Where things are
- Branch `feat/week1-foundation` (pushed); no PR yet. The checkout is on `feat/week1-foundation`; that's fine, because the 02:00 nightly review covers every branch.
- Open PRs: none.

## Next step
1. Nightly review fixes on `chore/nightly-master-check` (master check, README skip, new commits only, less noise); Vibe review, then PR with the user's OK.
2. Build week 1 on `feat/week1-foundation` in the plan's order: `pyproject.toml`, compose stack, researcher card, worker image, MAP/AGENTS/DECISIONS.
3. Vibe reviews the diff; open the PR with the user's OK.

## Open questions
- None. agy's settings and login folder are found at build time, then get their own proposed tests.

## Waiting for the user
- Nothing right now.
