# Usage

One row per run, appended by /end-session.
"My minutes" is the user's rough estimate (approvals, copies, checks).
Cell formats (read by `scripts/harvest_check.py`; any other text, empty included, is skipped, never guessed,
and reported once under WAITING FOR YOU): Claude % `S 2→14, W 72→76` (session and weekly, before→after);
Codex % `5h 1→56, W 0→25`; Fix rounds `c1 2, c2 1` or one number; My minutes one number (`0` if none);
`n/a` only in Codex % and Fix rounds (a run without Codex); n/a anywhere else is reported as skipped.
Cap: 150 lines.

| Date | Run | Task | Models + effort | Claude % (session, weekly: before → after) | Codex % (5h, weekly) | Fix rounds | Vibe reviews | My minutes | Result |
|------|-----|------|-----------------|--------------------------------------------|----------------------|------------|--------------|------------|--------|

First row: PR (c) MCP server, at its end.

## Sessions

One row per session: the starting token overhead noted by /start-session (the user's `/context` total, or "est." from the auto-loaded files). `harvest_check` alarms over 40,000 tokens.

| Date | Session | Starting overhead (tokens) | Source |
|------|---------|----------------------------|--------|
