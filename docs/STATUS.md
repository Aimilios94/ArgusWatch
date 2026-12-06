# STATUS

Updated 2026-12-06 (end of session c9f90899; Sonnet 5.5, budget mode).

## Done
- **PR #26 merged**: nightly model findings capped at medium; `harvest_check` fills the mode comparison in `routing.md`; replay candidates in `seeds.md`; Dot point 10; mode-switch proposal (not applied); PLAN points 36-38.
- 3 test files locked after mutation checks (nightly 9/10 → 10/10, mode comparison 15/17 → 17/17). Gate Linux 864 / Windows 849.
- Vibe: 1 medium (usage-cell checks switched off on rows with a mode) and 2 low, all fixed. Codex wrote all code (sol).
- Claude paid credits: €5.86 this session (€4.72 left); Codex 5h 0→10%, W 52→54%.

## Where things are
- PRs #26 and #27 merged (master a85e6b9). Threshold and Dot-scope docs on `chore/mode-threshold` (docs PR). The Codex clone is on master.
- Budget mode is ON; at the Claude weekly reset, Wed 9 Dec 20:00, you decide whether to switch (Sonnet medium; no PR (d) baseline, no hook/settings changes until then).
- The 7 Dec 02:00 nightly is the first run with the tree kill and the 2-hour cap (the medium cap only after #26 is merged).

## Next step
1. **Codex usage script** (Codex sol writes it): reads only Codex's local usage logs, never `auth.json` or credentials; writes only 5h %, weekly %, reset times and a read time to one small repo file Dot may read; proposed tests, mutation check, Vibe, lock. Check if Claude Code shows session/weekly % from the command line; if yes, include Claude. To settle in the spec: the file's path; the logs are in the codex container.
2. After the reset (your decision on the mode): `/context`, then **PR (d)** (limits, `api` service, `PgRunStore`, integration test; item 7 Claude-only baseline).
3. Parked: `ruff format` of the 2 `.claude/` files (findings #24); the unexplained `.py` dialog (#23).

## Open questions
- Hook gap (low): `| "sh"` / `| env sh`. Queued: a CRLF pin test; a mid-copy deadline test.
- Week 3: a queue consumer in the codex container; the agy login; per-run caps on notes and audit rows.
- Skill candidates at "draft due": Vibe review run, Codex run, clone sync, proposed to lock, STATUS resume commit.

## Waiting for the user
- Merge the docs PR. Update Dot's instructions (point 10, thresholds, role split).
- Check the 7 Dec 02:00 nightly report.
