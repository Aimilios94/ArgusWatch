# Deferred review lows

Lows from a Vibe review that the owner chose not to fix now. One row each, with the reason and a review date. Cap: 150 lines.
Written by Claude Code at `/end-session`; reviewed in the 5-day workflow review.

| Date | PR | Finding | Reason | Review date |
|------|----|---------|--------|-------------|
| 2026-12-18 | #78 | `scripts/quick_check.py` reads every test file with no byte cap when selecting tests | Local tool, low impact (owner) | 2026-12-24 |
| 2026-12-18 | #78 | `stages-*.jsonl` rotated files have no cap on count or total bytes | Local tool, low impact (owner) | 2026-12-24 |
| 2026-12-18 | #78 | The main-checkout guard in `quick_check.py` only applies on Windows | Local tool, low impact (owner) | 2026-12-24 |
| 2026-12-18 | #78 | Temp copies for the rename check use default permissions (secret-style names are skipped); `run_tool` has no deadline for a non-python command; `stage start` over a pending stop drops it silently | Last review's lows (3), none a real defect in normal use; no owner decision yet | 2026-12-24 |
