# Brief: "unknown" usage cells and new stage names (small PR; owner approved 19 Dec)

Branch `feat/unknown-cells` from `refs/remotes/github/master`. Task type: small host-script change with tests. Coder per routing: Codex GPT-6.2 Sol, medium (rule 29: round 2 same model, one effort higher). Check: Vibe on the final head, then the host gate; no Astra (no hook, gate or lock-helper code). Start only when no other Codex run is active.

## Smallest version that gives the owner the benefit

1. **`unknown` is a valid cell.** In `scripts/harvest_check.py` a USAGE.md cell equal to `unknown` (case-insensitive, trimmed) is accepted in four columns (Claude %, Codex %, Fix rounds, Starting overhead). **My minutes keeps refusing `unknown`** (a locked test `test_budget_row_reports_bad_my_minutes` pins the exact SKIPPED line; do not change it, and do not stop for it). For the four columns: no SKIPPED notice, no `skipped-cell` alarm, no alarm value computed from it. `n/a` keeps its current meaning (allowed only in Codex % and Fix rounds). Any other unreadable cell is still SKIPPED.
2. **Missing data stays visible.** `check()` prints one info line when at least one `unknown` cell exists: `UNKNOWN usage cells per column: Claude % 2, Codex % 0, Fix rounds 0, Starting overhead 0 (not alarms)`. It is not written to `alarms.md`. The 5-day workflow review reads this line.
3. **New stage names.** In `scripts/quick_check.py` the stage names become `quick_check`, `review`, `gate`, `waiting_owner`, `build`, `fix`, `brief`, `lock`. The report and the waiting share keep working: only `waiting_owner` counts as waiting; the new names count as work.

## Left out on purpose

- Any other cell format, the Claude percent format, or n/a rules.
- Making a missing figure an alarm (the info line is enough for the 5-day review).
- The three deferred lows of the quick check (24 Dec).
- Automatic stage timing; any edit to the gate, review, hooks or locked tests.

## Approved behaviour that must not change

An alarm fires once per (alarm, subject); n/a rules; the existing SKIPPED text for bad cells; the log cap and the 3-row budget; quick_check results, exit codes and log format. All existing proposed and locked tests pass unchanged (target 0 broken); the summary says whether any broke.

## Limits and stop conditions

- Stop only if a locked test other than the My minutes one expects the cell `unknown` to be reported as SKIPPED in one of the four columns.
- Stop only if a proposed or locked quick_check test expects `build`, `fix`, `brief` or `lock` to be refused as a stage name.
- Checked against the locked tests by the builder before launching.

## Tests, mutation, report

Proposed tests in `checks/proposed/unknown_cells/` (never the locked folder), each failing on the old head: `unknown` (any case, padded) accepted in each of the four columns (Claude %, Codex %, Fix rounds, Starting overhead) with no SKIPPED line and no alarm; `unknown` in My minutes still SKIPPED exactly as the locked test expects; `n/a` still refused in My minutes; a bad cell still SKIPPED; the info line counts per column and is absent with zero unknown cells and never lands in `alarms.md`; each new stage name accepted by `stage start` and `stage stop`; the report counts only `waiting_owner` as waiting. Mutation at least 90% of non-equivalent mutants with the count. Four-line summary and `## Usage` block. Do not edit any file under `docs/learning/` or any log; the builder adds the records.

## Learning hook (AGENTS rule 15)

Records: the info line in the harvest output; a `fix-rounds.md` row per round (added by the builder). Measured by unknown cells per column at each 5-day review (target: falling). Reviewed in the 5-day workflow review. Revert: remove the `unknown` allowance and the info line.
