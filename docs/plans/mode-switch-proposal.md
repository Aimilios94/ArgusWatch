# Proposal: mode switching with Dot (NOT applied)

Written 6 Dec 2026 at the user's request. Nothing here is a rule until the user approves it; until then AGENTS rule 17
and PLAN point 29 stand as written.

## Who reads the usage
Order of preference, none of which spends Claude tokens except the last:

1. **Dot reads the usage pages** (Claude: session and weekly %, paid credits; Codex: 5-hour and weekly %).
   Not tested: whether Dot can open them.
2. **A plain script (no AI) reads local logs for Dot** and prints the numbers.
   - Codex: confirmed on 6 Dec. Each session log in the codex container (`~/.codex/sessions/…/rollout-*.jsonl`) has
     `rate_limits` with `used_percent` and `resets_at` for the 5-hour and weekly windows. It is as fresh as the last
     Codex run.
   - Claude: the local transcripts give token counts only, not the plan's %, the reset time or the credit balance.
     Claude Code may pass rate limits to a status line command, which could save them to a file: not verified, and it
     would be a settings change.
3. **The builder checks**, only as a last resort (it costs Claude tokens).

So with today's evidence the script covers Codex. For Claude, Dot needs the usage page or the user's numbers.

## When Dot writes
At Claude or Codex usage above 85%, or at a reset. The brief: usage now (with the time it was read and from where),
the suggested mode, and why. Numbers that could not be read are marked "not verified".

## How a switch happens
1. The user says yes (relayed words count, AGENTS rule 12).
2. Only between tasks: the job is done, the gate passed, STATUS is committed.
3. The builder (or the user) changes `/model` and logs the switch in `docs/learning/routing.md`:

| Date | From → to | Usage at the switch | Suggested by | User's answer | Changed afterwards? |
|------|-----------|---------------------|--------------|---------------|---------------------|

## Full auto
After 5 approved switches in a row that the user did not change (no "no", no other mode, no switching back), propose
switching without asking. That is a new proposal and needs its own yes.

## Learning hook
- Records: the switch table above, in `docs/learning/routing.md`.
- Measured: suggestions accepted unchanged; times a limit stopped a task anyway; Claude tokens spent on usage checks.
- Reviewed: Dot's 5-day review.
- Revert: remove the rule and go back to AGENTS rule 17 (the user switches modes).
