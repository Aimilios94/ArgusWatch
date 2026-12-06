# MCP use

From week 3, /end-session summarizes the MCP server's call log here, one block per session (runs with MCP calls only).
Purpose: tune the 4,000-character limit, the tool set and the git tools' cost (each git call copies the repo's git
metadata first: track its time to see if the per-call copy is too slow). Dot reviews it in the 5-day review; any change to tools or
limits goes through tests and the user's yes. Never arguments, paths or result text: counts and tool names only.
Cap: 150 lines.

## Sessions

| Date | Runs | Calls / errors per tool | Fence refusals | Cut results / read_more calls | Git call time (median / max ms) | Unused tools |
|------|------|-------------------------|----------------|-------------------------------|---------------------------------|--------------|

No rows yet: the MCP server runs for agents from week 3. The call log it summarizes is a week 3 code item (with
tests and the user's yes); it records each call's duration.
