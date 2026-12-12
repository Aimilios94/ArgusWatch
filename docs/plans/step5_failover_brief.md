# Step 5 brief (stub): failover and the budget ladder

Owner's scope, 12 Dec 2026. Scope only: no work on it yet. It comes after step 4.

## First item of the design: safe setup for the Codex extension

The Codex VS Code extension runs commands on the Windows host unless they go through `docker exec`. The design starts here.

## Backups per role

- Each role has a backup model.
- Codex works as host builder in main, with the same fences and hooks, when Claude is out.
- Claude is the coder when Codex is out.
- The reviewer is never the author's model.
- The owner relays if Dot is down.
- A switch because a budget ran out is automatic; for important jobs it needs the owner's OK. Log each switch in `docs/learning/routing.md`.

## Also in scope

- Find out why the Codex clone has a `.env` (AGENTS rule 11 says it has none). Do not read the file.

## Automatic budget ladder

For all roles and models. Checked only between jobs; a started job always finishes.

| 5h window left | What runs |
|---|---|
| 40% or more | the normal model and effort |
| 20% to under 40% | a high-effort job drops to medium on the same model; medium jobs stay as they are |
| under 20% | switch to the backup model at medium, only if the backup has at least 40% left (Opus → Sonnet counts as a model change) |
| both low | stop and ask the owner |

- Effort never goes to low.
- Design and important jobs never step down automatically.

- A job starts only under the reset-aware start rule below.
- Week under 20% left: start at the effort-down step.
- Back to normal automatically after the reset (over 40%).
- A one-line owner message on every switch, down or up.
- High effort (Astra high, Opus) is used only for design and important jobs. Normal jobs run at normal effort (Sol medium, Sonnet medium).
- Never downgraded automatically (ask the owner instead: wait for the reset or go anyway): design, owner `.ps1` scripts and migrations, lock moves and fences, security fixes, review.
- The reviewer is never the author's model.

## Reset-aware start rule

Reset-aware start rule, for all models. A job starts if any of these is true: (1) % left >= 2x the median cost of the last 5 jobs of that type; (2) % left >= 1x that cost and the reset is <= 60 min away (if it runs out, it pauses and continues in the same session after the reset); (3) wait for the reset only if % left is below 1x the job's usual cost; if there's enough for the job, start, because unused budget is lost at the reset (evidence: 4a.4 started with 33% left and 10 min to the reset). Never rely on the reset (full 2x margin needed): owner .ps1 scripts, migrations, lock moves, push and PR. A job that hits the limit mid-run is logged as 'paused by limit' and continues in the same session after the reset. The same rule applies to the weekly limit. Hook: log per job: % left at start, minutes to reset, cost, limit hit mid-job, pause minutes, pass/fail, fix rounds; review at /end-session; tighten rule 2 if pauses cause breakage or extra fixes, loosen it if they never hurt; revert = roster setting 'reset_aware: off'.

## Hook

- Recorded: every check and switch in `docs/learning/routing.md` (job, level, % left, cost, pass/fail, fix rounds).
- Measured and reviewed: compare the levels at `/end-session`; raise or lower the thresholds from the data.
- Reverted: the roster setting `switching: manual`.

## Until then

Every Codex run starts a job only with at least 30% of the 5h window left, otherwise it stops and asks the owner.

## Owner decisions (12 Dec 2026)

- Automatic when a budget runs out; the owner's OK for important jobs. Step 5 updates AGENTS rule 17 and PLAN point 45 to match.
- Effort never goes to low. Opus → Sonnet is a model change, so it belongs to the under-20% step.
