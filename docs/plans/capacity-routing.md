# Capacity routing (spec and pilot notes)

Status: rules in use by hand from the merge of this PR; no routing code yet. Rules: PLAN point 45, AGENTS rule 17.
This is also the pilot for the product version (an explicit exception to AGENTS rule 8; user, 7 Dec 2026).
Every rule here applies to every model unless it names one (PLAN point 44).

## Roles and ranked models

| Role | 1st | 2nd | Never |
|------|-----|-----|-------|
| Planner / orchestrator | Claude (Opus; Sonnet medium when only orchestrating) | Codex (only if the proposal below is approved) | Vibe |
| Coder | Codex (astra hard, sol easy; point 30) | Claude | Vibe (no code, no file writes; rule 11) |
| Reviewer | Vibe | Claude, then Codex | the family that coded the diff |

## Status per window

Windows: 5-hour and weekly (Claude, Codex: from the usage file) and monthly (Mistral: from a screenshot). A model's status is the worst of its windows.

| Status | Used | Allowed |
|--------|------|---------|
| green | under 70% | anything that passes the fit check |
| amber | 70% to under 85%, or unknown | small tasks only |
| red | 85% or more, at the limit, or on paid credits | no new task without the user's yes |

Source: `runs/usage/latest.json` (the builder and Dot read the same file); screenshots for what it can't hold (paid credits in €, Mistral). A reading older than its window's reset counts as unknown.

## Fit check (decides, not the colour alone)

A task starts only if, in every window of the model: used % + estimated task % + 10 points of reserve ≤ 100. Otherwise swap the role or split the task. If a reset is near, compare waiting with swapping and take the cheaper; near means: 5-hour reset within 1 hour, weekly within 12 hours, monthly within 3 days. These three self-tune like the other thresholds (from the swap log; each change needs the user's yes; step and bounds are proposed with the first change). The fit check never widens what a colour allows.

Starting estimates (guesses until the log has data; % of the window):

| Size | Codex 5h / week | Claude 5h / week | Claude euros on credits | Vibe month |
|------|-----------------|------------------|-------------------------|------------|
| small (docs, one script) | 10 / 2 | 15 / 3 | €3 | 1 |
| medium (one feature PR) | 30 / 5 | 40 / 8 | €6 | 1 |
| large (an MVP item) | 70 / 12 | 90 / 20 | €12 | 3 |

Each task logs estimate and real in `routing.md` ("Capacity log"); the next estimate uses the last real figure of that size.

## Swaps

- Swap only the affected role; the others stay.
- Only at task boundaries. A limit mid-task: WIP commit and STATUS, then the next green model continues (no green model: stop and ask).
- Before each swap Dot sends the user a brief; it needs the user's yes. After 5 approved swaps with no change, propose automatic swaps.

## Efficiency

- Reorder the queue: first the tasks that need the red model least.
- A model that turns amber first does the work only it does best, before going red (example: Opus writes the next specs).
- Heavy tasks go right after a near reset.

## Labels (the old "modes")

Derived from the statuses, the same way for every model:
- `normal`: all green.
- `tight: <models>`: the amber ones (still working, small tasks only).
- `low: <models>`: the red ones (no new tasks).
Both can appear, e.g. `tight: Codex; low: Claude`. The old "budget mode" is `low: Claude`.

The USAGE `Mode` column takes the label automatically once the code exists. Until then it keeps `budget` (= `low: Claude`) or `normal`, because `harvest_check` compares only those two.

## The `low: Claude` case (was budget mode)

Claude runs on Sonnet medium and only orchestrates (approval questions, git, the gate script, summaries); Codex writes specs, tests and code; Vibe reviews; sessions are short; no Claude-heavy work (hook or settings changes, the PR (d) baseline). If Codex is the red one instead, Claude codes.

## Learning

- Records: every swap in `routing.md` ("Swaps": date, roles, reason, result, wait hours avoided); estimate vs real per task.
- Review: Dot's 5-day review. After 5 swaps the builder proposes ranking changes.
- The 70 and 85 lines self-tune together, from the weekly line of point 40: 2 weeks running out → 10 points lower; 2 weeks with 20% or more unused → 5 higher; both stay within 60 to 95%; each change needs the user's yes.
- Measured by: limit stops mid-task, paid euros per week, unused % at resets, estimate error.
- Revert: `git revert` of the PR brings back budget mode (points 29, 39, 40).

## Proposal, not applied (pilot in a later session): Codex orchestrates when Claude is red

- Codex plans and drives the task in its clone; the clone keeps no push credentials and no `.env`.
- A plain host script (no AI) fetches the branch, runs the gate and the Vibe review, and shows the result; after the user's yes it pushes and opens the PR.
- Open: which GitHub token the script uses (not the user's personal `gh` login); how hook-fenced steps (locks) happen without Claude.

## Pilot notes for the product

What works:
- Codex limits are readable by script (`app-server account/rateLimits/read`), and matched the user's screen on 7 Dec.

What failed:
- Claude limits: the status line does not run in the VS Code panel (7 Dec). From the terminal CLI it works and matched the user's screen, so the numbers are only as fresh as the last terminal message.
- A session on paid credits has no % at all, only euros, shared with the user's other Claude chats.

What the product version needs:
- A usage reading per provider that does not depend on a particular editor or screen.
- Paid credits and monthly budgets as windows, with a stated source and read time.
- A per-task cost estimate store (size, model, estimate, real).
- One status computation used by both the router and the notifier.

## Decided (user, 7 Dec)

1. "10% reserve" is 10 points of the window.
2. Amber's "work only it does best" is still small (one spec at a time).
3. "Near a reset" is per window (see the fit check).
4. "Reviewer never equals coder" is per model family.
5. The USAGE `Mode` column keeps `budget` / `normal` until the labels are coded.
