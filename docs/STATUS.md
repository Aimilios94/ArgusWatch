# STATUS

Updated 2026-12-06 (end of session c9f90899; Sonnet 5.5, budget mode).

## Done
- **PR #26 open** (`chore/nightly-medium-cap`): nightly model findings capped at medium; `harvest_check` fills the mode comparison in `routing.md`; replay candidates in `seeds.md`; Dot point 10; mode-switch proposal (not applied); PLAN points 36-38.
- 3 test files locked after mutation checks (nightly 9/10 → 10/10, mode comparison 15/17 → 17/17). Gate Linux 864 / Windows 849.
- Vibe: 1 medium (usage-cell checks switched off on rows with a mode) and 2 low, all fixed. Codex wrote all code (sol).
- Claude about €3.5 of the €10.58 left (estimate); Codex 5h 0→10%, W 52→54%.

## Where things are
- Branch `chore/nightly-medium-cap`, pushed; the only open PR is #26. Master 404fe62.
- Budget mode is ON until the Claude weekly reset, Wed 9 Dec 20:00 (Sonnet medium; no PR (d) baseline, no hook/settings changes until then).
- The 7 Dec 02:00 nightly is the first run with the tree kill and the 2-hour cap (the medium cap only after #26 is merged).

## Next step
1. Merge #26; then short sessions until the reset. At the reset: `/context`, `/model` Opus, then **PR (d)** (limits, `api` service, `PgRunStore`, integration test; item 7 Claude-only baseline for pilot 2).
2. Parked: `ruff format` of the 2 `.claude/` files (findings #24); the unexplained `.py` dialog (#23).

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`. Queued: a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.
- Skill candidates at "draft due": Vibe review run, Codex run, clone sync, proposed to lock, STATUS resume commit.

## Waiting for the user
- Merge #26. Paste point 10 into Dot's instructions. Approve or change the mode-switch proposal.
- My minutes and the real euros for this session's USAGE row. Check the 7 Dec 02:00 nightly report.
