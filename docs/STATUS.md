# STATUS

## For me
- Where we are: all three pieces of the Codex-leads pilot are built and tested; the pull request waits for your merge.
- Next: you merge, then start the leftovers session with Codex leading.
- Waiting for you: merge; your minutes for this session.
- Costs: Claude credits €7.91 (about €6.60 used tonight); Codex week 74%; Mistral €1.96 of €255.
- Open risks: the publish script has never really pushed; Codex's weekly limit is close to full until 10 Dec.

Updated 2026-12-08 about 02:30 UTC (session 8e216d12; Sonnet 5.5, low: Claude).

## Done (branch `chore/codex-orchestrator`, PR open)
- Pilot part 2: `session_host.py review|gate --branch`; part 3: `scripts/publish_pr.py` (only the owner runs it); 2 tests locked.
- Model tracking per task and review (PLAN 49); paid balance margin smoothed (PLAN 48).

## Next session: leftovers (47b), Codex leading. After the merge, in `C:\Projects\ArgusWatch`:
1. `git switch master; git pull --ff-only`
2. `git -C C:\Worktrees\ArgusWatch-codex -c core.hooksPath=/dev/null fetch C:\Projects\ArgusWatch master`
3. `git -C C:\Worktrees\ArgusWatch-codex -c core.hooksPath=/dev/null switch -c chore/pilot-leftovers FETCH_HEAD`
4. `uv run python scripts/session_host.py start`
- Work: vault script into `scripts/` with tests; board screenshot values and Codex refresh; the 3-failed-nights rule; `test_nightly_timeout.py` writing into the real `runs/nightly/` (proposed first); why master's nightly tests time out; per-task tokens for Codex-led sessions (and per-task Claude tokens if possible), so rows don't stay `n/a`.
- After that merge, show the user before running: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`
- Then PR (d) after the Claude reset (Wed 9 Dec 20:00).

## Open
- Balance estimate: €7.91 at 02:20 UTC; rate €0.60/M, margin 30%; monthly cap €82 (€69.21 used at 01:25).
- Vault until then: `python C:\Vault\tools\vault_sync.py`. Ask on 21 Dec if the vault was used.
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
- Dot: add `runs/usage/latest.json` to its Desktop Commander read scope.
