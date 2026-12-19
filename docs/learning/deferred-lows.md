# Deferred review lows

Lows from a Vibe review that the owner chose not to fix now. One row each, with the reason and a review date. Cap: 150 lines.
Written by Claude Code at `/end-session`; reviewed in the 5-day workflow review.

| Date | PR | Finding | Reason | Review date |
|------|----|---------|--------|-------------|
| 2026-12-18 | #78 | `scripts/quick_check.py` reads every test file with no byte cap when selecting tests | Local tool, low impact (owner) | 2026-12-24 |
| 2026-12-18 | #78 | `stages-*.jsonl` rotated files have no cap on count or total bytes | Local tool, low impact (owner) | 2026-12-24 |
| 2026-12-18 | #78 | The main-checkout guard in `quick_check.py` only applies on Windows | Local tool, low impact (owner) | 2026-12-24 |
| 2026-12-18 | #78 | Temp copies for the rename check use default permissions (secret-style names are skipped); `run_tool` has no deadline for a non-python command; `stage start` over a pending stop drops it silently | Last review's lows (3), none a real defect in normal use; no owner decision yet | 2026-12-24 |
| 2026-12-19 | nightly-fix | Crash traceback redaction covers only the home path and the values of environment variables named KEY, TOKEN, SECRET, PASSWORD or CREDENTIAL; a secret that appears in the traceback text from another source (file content, URL, connection string) is printed as is | Local read-only report, nightly reads no secret files; owner asked for the traceback to be back | 2026-12-24 |
| 2026-12-19 | nightly-fix | The crash report sentence "nothing was changed" can be false for the journal file (it may have grown); the report now adds a line saying the sentence refers to state.json and parts.json | Old locked test pins the exact sentence | 2026-12-24 |
