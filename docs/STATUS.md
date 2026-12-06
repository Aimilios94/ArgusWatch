# STATUS

Updated 2026-12-06 (end of the budget-mode cleanup session, 6a3fb3d3; Sonnet medium, budget mode).

## Done
- Merged: PRs #3–#13, #15–#23. **#23** (master 87c2b4b): budget mode, split then route, start-token cap 20,000 on our part, process-stop rule, mutation check before every lock (PLAN points 29–34, AGENTS rules 17–20), nightly tree kill + 2-hour cap, gate newline check (`runs/gate/warnings.txt`), USAGE `Mode` column.
- 3 tests locked after a Codex mutation check (24/33 → 31/33 killed; 2 accepted); 1 locked test changed for the 20k cap. Gate Windows 834 / Linux 849.
- Pilot 2 stays provisional; Codex did the code (astra high hard part, sol easy part, mutation checks), Vibe reviewed, Claude gated.
- Claude paid credits: first €20 spent; of the second €20, €9.42 went on this session (€10.58 left). Codex 5h 0→55%, W 44→52%.

## Where things are
- IN PROGRESS (session c9f90899): branch `chore/nightly-medium-cap` in the Codex clone: nightly model findings capped at medium + 3 `newline=` fixes. Order: Codex sol → mutation check → gate → Vibe → one approval question (locks, push, PR). Stop if paid credits drop below €5. Master 404fe62.
- Budget mode is ON until the Claude weekly reset, Wed 9 Dec 20:00 (Sonnet medium; no PR (d) baseline, no hook/settings changes until then).
- The 7 Dec 02:00 nightly is the first run with the tree kill and the 2-hour cap.

## Next step
1. Until the reset: short sessions; Dot-checked nightly; parked items only (below). At the reset: `/context`, switch `/model` to Opus, then **PR (d)** (limits, `api` service, `PgRunStore`, integration test; item 7 Claude-only baseline for pilot 2).
2. Parked (findings.md #22–#24): medium cap on model findings (likely one locked test), `ruff format` of 3 protected files, 3 `newline=` hits in the locked `test_harvest_check.py` (lines 46, 47, 52).

## Open questions
- `.py` open dialog (5 Dec ~11:37) is unexplained: the user screenshots it with the time if it returns.
- Hook gap (low): `| "sh"` / `| env sh`. Queued: a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.
- Skill candidates at "draft due": Vibe review run (12), Codex run (14), clone sync (14), proposed to lock (7), STATUS resume commit (10).

## Waiting for the user
- Merge the end-session PR (after the push OK).
- Check the 7 Dec 02:00 nightly report.
