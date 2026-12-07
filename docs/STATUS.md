# STATUS

Updated 2026-12-07 (session f284b811; Sonnet 5.5, budget mode). Resume point.

## Plan (user, 7 Dec)
- PR A (`feat/usage-script`): task 1 usage script (`scripts/usage.py` → `runs/usage/latest.json`), task 2 docs (usage-check rule, paid list in USAGE.md, "For me" box in STATUS).
- PR B: task 3 capacity routing (docs + proposal, spec `docs/plans/capacity-routing.md`, DECISIONS exception to rule 8).
- PR C: task 4 nightly (bookmark per diff part; findings #6, #12; 10-min test timeout; `_rust.pyd` leftover as low; log verdicts).
- Task 5 last (no PR): Obsidian read-only clone at `C:\Vault\ArgusWatch`, hourly pull task after the user's OK.
- Per PR: proposed tests, mutation check, Vibe, one approval question (locks, Copy-Item, scheduled task, push, PR).
- STOP and tell the user if Claude credits drop below €3 (€15.83 at the start, 7 Dec).

## Now
- PR A open: #29 (waiting for the user's merge).
- PR B (`feat/capacity-routing`): approved; push and open after #29 is merged.
- PR C (`fix/nightly-bookmark`, stacked on B): checked; waiting for the approval (2 locks, DECISIONS rows, push after B).
- Task 5: vault cloned and synced once; the hourly scheduled task waits for the OK.
- Idle since 2026-12-07 ~21:55 UTC; session f284b811-eab5-46de-aab1-63c0089c345d.

## Where things are
- #28 merged (master ecc0251). Budget mode until Wed 9 Dec 20:00.

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`. Queued: a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.
- Parked: `ruff format` of 2 `.claude/` files (findings #24); the `.py` dialog (#23). PR (d) after the reset.
