# STATUS

Updated 2026-12-04 (end of session).

## Done
- Week 1 tests locked (76 in `checks/locked/{stack,worker,boot}/`, plus the worker policy, vibe policy and login checks).
- Nightly review fixes merged (PR #3): new commits only, `--first-parent` master check, README skip, max 10 model findings with file and line; 16 tests in `checks/locked/nightly/`.
- Week 1 built (MVP items 1–3): `pyproject.toml`, the compose stack (postgres + pgvector, redis 8, `cli-auth-init`, worker), the worker image (claude, vibe, agy), the researcher card, docs.
- Worker policies: claude has a root-owned managed settings file (no claude.ai connectors, only the `arguswatch` MCP server, no auto or bypass mode); vibe is forced to `ask`, with no auto-approve.
- Logins done: claude (Pro) and vibe (key in `~/.vibe/.env` on `cli-auth`). Results: 56 default, 30 integration, 2 login and 5 policy tests pass; ruff is clean.
- The online plan is the only master copy; `/end-session` reminds you to sync the plan.
- Vibe reviewed the whole branch: 5 findings, none to fix now (verdicts in PR #4).

## Where things are
- Branch `feat/week1-foundation` (pushed). The checkout is on it; the 02:00 nightly review covers every branch.
- Open PRs: #4 "Week 1: stack and worker" (do not merge yet).

## Next step
1. The user runs the reboot test (`uv run pytest -m reboot`), then merges PR #4.
2. The user exports the online plan to `docs/PLAN.online.md`. I diff it against `docs/PLAN.md` and list what the online copy is missing. Once that is fixed online, I commit "Sync PLAN.md with the online plan".
3. Week 2, per `docs/PLAN.md` "MVP plan".

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new repo under `C:\Projects` needs its own env-mask line in `docker-compose.yml`. The live test fails until it has one.

## Waiting for the user
- Reboot test, then merging PR #4.
- Send this session's DECISIONS rows (3 Dec) to the planning chat, then export the plan to `docs/PLAN.online.md`.
