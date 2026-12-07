# STATUS

## For me
- Where we are: the usage file is merged; the routing rules and the nightly fix are ready; your vault works.
- Next: in a fresh, short session, move the vault script into the project; then pilot Codex as the leader.
- Waiting for you: merge the routing PR, so the nightly PR can follow.
- Costs this week: Claude credits €5.72 left (stop at €3); Codex week 57%; Mistral €1.76 of €255.
- Open risks: why the night tests time out is unknown; the vault only updates when run by hand for now.

Updated 2026-12-07 (session f284b811, id f284b811-eab5-46de-aab1-63c0089c345d; stopped to save credits).

## Where things are
- #29 merged. PR B `feat/capacity-routing` pushed. PR C `fix/nightly-bookmark` local (2 tests locked): push and PR after B merges.
- Vault: `C:\Vault\ArgusWatch`, synced by hand with `python C:\Vault\tools\vault_sync.py`; no scheduled task yet.

## Rest of PR C (fresh session, approved 7 Dec)
- Move `C:\Vault\tools\vault_sync.py` to `scripts/vault_sync.py` with tests, mutation check, Vibe, lock.
- Board: Claude credits and Mistral from the "Last screenshot" line in USAGE.md, with its date, marked "from screenshot".
- Hourly run refreshes Codex read-only (`usage.py codex`) first; every value keeps its read time.
- Nightly: a part failing 3 nights is "not reviewed", move on, log in findings.md, show in the For me box.
- After the merge, show the user this line BEFORE running it: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`

## Next session's first task (before PR (d))
- Pilot Codex as orchestrator: Codex versions of /start-session and /end-session, same gates, one approval question; a plain push/PR script run after the user's yes; Dot may start a session (claude or codex, whichever is green in the usage file) via Desktop Commander, with a scope change the user approves. Full checks; learning log: sessions per orchestrator, gate passes, fix rounds, cost.
- PR (d) right after Wednesday's Claude reset (9 Dec 20:00).

## Open
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
