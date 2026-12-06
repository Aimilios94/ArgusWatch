# Mode switching with Dot (approved 6 Dec 2026)

Approved by the user on 6 Dec 2026 with the fallback below; the rules are PLAN point 39 and AGENTS rule 17.

## Who reads the usage
Dot gets the numbers from the user's screenshots (PLAN point 41). The usage script (PLAN point 39) is not built yet;
once it exists Dot reads its small file. The builder checks only as a last resort (it costs Claude tokens).
Confirmed 6 Dec: Codex's session logs (`~/.codex/sessions/…/rollout-*.jsonl` in the codex container) hold
`used_percent` and `resets_at` for both windows, as fresh as the last Codex run.

## When Dot writes
At usage above the threshold (PLAN point 40), or at a reset. The brief: usage now (with the time it was read and from where),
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
- Revert: `git revert` of the PR (rule 17 goes back to automatic on and off).
