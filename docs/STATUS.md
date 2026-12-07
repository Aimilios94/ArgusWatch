# STATUS

## For me
- Where we are: usage numbers and the routing rules are in; the night-review fix is up for you to merge; your vault opens.
- Next: try Codex as the leader, let it finish the leftovers, then the next product step after Wednesday.
- Waiting for you: merge the night-review PR, and tell me your minutes.
- Costs this week: Claude credits €5.72 at 22:02 (less now; stop at €3); Codex week 57%; Mistral €1.76 of €255.
- Open risks: why the night tests time out is unknown; the vault updates only when run by hand.

Updated 2026-12-07 (end of session f284b811; Sonnet 5.5, low: Claude).

## Done
- #29 (usage file) and #30 (capacity routing) merged. PR C `fix/nightly-bookmark`: nightly per-part progress, timeout log, vault rule; 2 tests locked.

## Paid balance rule (user, 7 Dec; PLAN 48, AGENTS 23)
- Keep a running estimate: last screenshot balance minus tokens since × latest real rate, plus a margin for the planning chat (25% now; self-tunes from estimate vs real, 10 to 100%); say it between tasks; warn at an estimated €5; never cross €3 blind.
- Last: €10.09 (screenshot, 7 Dec about 22:45 UTC); rate €0.58/M, margin 10%.
- #32 merged; `master`, the Codex clone and the vault were synced on 7 Dec.

## Now (session 8c3a0636, branch `chore/codex-orchestrator`)
- Part 1 (`session_host.py`) is commit 88d24c9 on `feat/orchestrator-pilot` in the Codex clone; Linux gate and 28 proposed tests pass. Vibe: 1 high, 1 medium (false), 2 low; waiting for the user's yes on a fix round.
- 7 Dec about 23:10: power cut; nothing lost. Part 2 waits for the Codex 5-hour reset (01:06 UTC), new session.
- The leftovers also fix `test_nightly_timeout.py` writing into the real `runs/nightly/tests_timeout.log` (user yes, proposed first).

## Next session, in this order
1. Codex orchestrator pilot (PLAN point 47a).
2. The leftovers as the pilot's first real test, run by Codex (47b): vault script into `scripts/` with tests; board screenshot values and Codex refresh; the 3-failed-nights rule. After that merge, show the user this line before running it: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`
3. PR (d) after the Claude reset (Wed 9 Dec 20:00).

## Open
- Vault until then: `python C:\Vault\tools\vault_sync.py`. Ask on 21 Dec if the vault was used.
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
- Dot: add `runs/usage/latest.json` to its Desktop Commander read scope.
