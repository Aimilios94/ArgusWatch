# Harvest alarms

Written by scripts/harvest_check.py at each /end-session; each alarm appears once. Dot reads this file.
Cap: 150 lines; older rows move to `alarms-archive.md` (never deleted; `harvest_check.py` reads both).

| Date | Alarm | Subject | Message |
|------|-------|---------|---------|
| 2026-12-13 | lesson-unapplied | L-20261213-03 | L-20261213-03: Missing changed anchor for test-proof evidence. |
| 2026-12-13 | usage-claude | 2026-12-13T1046_codex-container-checks | 2026-12-13T1046_codex-container-checks: T usage 2.64e+07 vs median 1.02e+07 of earlier runs |
| 2026-12-13 | usage-claude | 2026-12-13T1229_shared-core-4b1 | 2026-12-13T1229_shared-core-4b1: T usage 2.4e+07 vs median 1.05e+07 of earlier runs |
| 2026-12-13 | usage-codex | 2026-12-13T1229_shared-core-4b1 | 2026-12-13T1229_shared-core-4b1: 5h usage 21 vs median 11 of earlier runs |
| 2026-12-13 | lesson-unapplied | L-20261213-04 | L-20261213-04: A materially revised lesson must advance its rev tag. |
| 2026-12-13 | lesson-unapplied | L-20261213-06 | L-20261213-06: Evidence needs distinct approved landings and a recorded comparison. |
| 2026-12-13 | usage-codex | 2026-12-13T1333_shared-core-4b2 | 2026-12-13T1333_shared-core-4b2: 5h usage 49 vs median 21 of earlier runs |
| 2026-12-13 | fix-rounds | 2026-12-13T1046_codex-container-checks/run | 2026-12-13T1046_codex-container-checks: run needed 4 fix rounds |
| 2026-12-13 | my-minutes | 2026-12-13T1333_shared-core-4b2 | 2026-12-13T1333_shared-core-4b2: your minutes went up twice in a row (60 → 100 → 150) |
| 2026-12-13 | recurring-bug | known limit / 25, 26, 27 | known limit: 10 confirmed findings (25, 26, 27, 35, 36, 37, 41, 43, 47, 48); propose a regression or hook |
| 2026-12-16 | usage-codex | 2026-12-15T2200_obsidian-dashboard | 2026-12-15T2200_obsidian-dashboard: 5h usage 56 vs median 23 of earlier runs |
| 2026-12-16 | fix-rounds | 2026-12-15T2200_obsidian-dashboard/run | 2026-12-15T2200_obsidian-dashboard: run needed 4 fix rounds |
| 2026-12-16 | my-minutes | 2026-12-15T2200_obsidian-dashboard | 2026-12-15T2200_obsidian-dashboard: your minutes went up twice in a row (15 → 90 → 240) |
| 2026-12-17 | lesson-evidence-drift | L-20261213-04 | L-20261213-04: Wrong digest for expertise evidence. |
| 2026-12-17 | lesson-evidence-drift | L-20261213-06 | L-20261213-06: Wrong digest for rule evidence. |
| 2026-12-17 | lesson-evidence-drift | L-20261213-10 | L-20261213-10: Wrong digest for expertise evidence. |
| 2026-12-17 | lesson-unapplied | L-20261213-10 | L-20261213-10: Missing changed anchor for applied evidence. |
| 2026-12-17 | usage-claude | 2026-12-16T1956_launcher-summary | 2026-12-16T1956_launcher-summary: T usage 2.08e+07 vs median 9.8e+06 of earlier runs |
| 2026-12-17 | usage-claude | 2026-12-18T0025_guard-two-fixes | 2026-12-18T0025_guard-two-fixes: T usage 3.17e+07 vs median 1.02e+07 of earlier runs |
| 2026-12-17 | fix-rounds | 2026-12-18T0025_guard-two-fixes/run | 2026-12-18T0025_guard-two-fixes: run needed 4 fix rounds |
| 2026-12-18 | lesson-unapplied | L-20261213-05 | L-20261213-05: A materially revised lesson must advance its rev tag. |
| 2026-12-18 | lesson-unapplied | L-20261213-09 | L-20261213-09: A materially revised lesson must advance its rev tag. |
| 2026-12-18 | lesson-unapplied | L-20261216-02 | L-20261216-02: A reworded lesson needs verified evidence. |
| 2026-12-18 | skipped-cell | 2026-12-16 2026-12-16T1956_launcher-summary/My minutes | 'n/a' not in the agreed format |
| 2026-12-18 | skipped-cell | 2026-12-17 2026-12-16T2040_gate-docs-list/My minutes | 'n/a' not in the agreed format |
| 2026-12-18 | skipped-cell | 2026-12-17 2026-12-18T0025_guard-two-fixes/My minutes | 'n/a' not in the agreed format |
| 2026-12-18 | skipped-cell | 2026-12-18 2026-12-18T2219_harvest-archive/Claude % | 'T n/a' not in the agreed format |
| 2026-12-18 | skipped-cell | 2026-12-18 2026-12-18T2230_quick-check/Claude % | 'T n/a' not in the agreed format |
