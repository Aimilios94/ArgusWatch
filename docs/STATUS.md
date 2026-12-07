# STATUS

## For me
- Where we are: the first piece of the Codex-leads pilot works and is saved online; no pull request yet.
- Next: a new session after 01:06 UTC builds piece 2 (Codex gets tests and review run for it).
- Waiting for you: nothing now.
- Costs: Claude credits €5.62 (warn at €5, stop at €1 for this build); Codex week 64%; Mistral €1.82 of €255.
- Open risks: the start script has not yet run a real session; why the night tests time out is unknown.

Updated 2026-12-07 about 23:50 UTC (short close of session 8c3a0636; Sonnet 5.5, low: Claude).

## Done
- #29 (usage file) and #30 (capacity routing) merged. PR C `fix/nightly-bookmark`: nightly per-part progress, timeout log, vault rule; 2 tests locked.

## Paid balance rule (user, 7 Dec; PLAN 48, AGENTS 23)
- Keep a running estimate: last screenshot balance minus tokens since × latest real rate, plus a margin for the planning chat (25% now; self-tunes from estimate vs real, 10 to 100%); say it between tasks; warn at an estimated €5; never cross €3 blind.
- Last: €5.62 (screenshot, 7 Dec about 23:45 UTC); rate €0.54/M, margin 10%.
- #32 merged; `master`, the Codex clone and the vault were synced on 7 Dec.

## Now (session 8c3a0636, branch `chore/codex-orchestrator`)
- Part 1 (`session_host.py` + Codex prompts) is on this branch; its test is locked.
- Next, in a NEW session after 01:06 UTC: part 2 (host runs gate and Vibe), then part 3 (publish script run by the user), then the leftovers (47b). Pushed, no PR.
- The leftovers also fix `test_nightly_timeout.py` writing into the real `runs/nightly/tests_timeout.log` (user yes, proposed first).

## Next session, in this order
1. Codex orchestrator pilot (PLAN point 47a).
2. The leftovers as the pilot's first real test, run by Codex (47b): vault script into `scripts/` with tests; board screenshot values and Codex refresh; the 3-failed-nights rule. After that merge, show the user this line before running it: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`
3. PR (d) after the Claude reset (Wed 9 Dec 20:00).

## Open
- Vault until then: `python C:\Vault\tools\vault_sync.py`. Ask on 21 Dec if the vault was used.
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
- Dot: add `runs/usage/latest.json` to its Desktop Commander read scope.
