# Step 5 brief: failover and the budget ladder

Owner's scope, 12 Dec 2026; requirements completed 13 Dec 2026. This brief asks for a design only.

## Your task (design pass)

Write `docs/plans/step5_failover_design.md` and change no other file. Write no code and no tests. It is at most 250 lines. Cite the files you checked. Where this brief conflicts with the repo, or two requirements conflict, say so under "Questions for the owner", with a suggestion for each; do not pick silently.

## The design must cover all eight

1. **Codex VS Code extension and launcher.** A safe setup of the extension, so it cannot run host commands by accident (it runs them on Windows unless they go through `docker exec`). Design this first. A launcher script replaces hand-typed `codex exec`, with: the missing-settings fix, a timeout, an output log, recovery of an interrupted run (record start time and head, find an unfinished run at the next start, offer discard and relaunch), refusal of a finished task without `summary.md`, and a helper for the gate's `--allow-locked` call so it is never hand-written.
2. **A backup model per role.** Codex works as host builder in main, with the same fences and hooks, when Claude is out. Claude is the coder when Codex is out. The reviewer is never the author's model. The owner relays if Dot is down.
3. **The budget ladder** (table below). Effort never goes below medium. Design and important jobs never step down automatically. Switches are automatic only when a budget ran out.
4. **The reset-aware start rule**, built properly, replacing the interim one (PLAN point 55 area; find where it is written and say so if it is not there).
5. **Every switch logged** in `docs/learning/routing.md`, with a one-line message to the owner. Say the exact new text for AGENTS rule 17 and PLAN point 45.
6. **Why the Codex clone has an env file** although AGENTS rule 11 says it has none, and the fix. Never open or read that file.
7. **The fix-round rule (AGENTS rule 29)** wired into failover: after 2 rounds the owner chooses, and "switch model" becomes a possible choice.
8. **A self-learning hook for each part** (what is recorded and where, how it is measured, who reviews it, how it is reverted), and an **implementation plan for GPT-6.2 Sol**, split into PRs that each stay under the review limit (take the limit from the review code and state it), with records in their own PR. Per part, say how it applies to Claude Code, Codex, Vibe and Dot, or why not (rule 26). Label each sub-task hard or easy with its files (rule 18), and list the locked tests each PR touches.

## The ladder

Checked only between jobs; a started job always finishes.

| 5h window left | What runs |
|---|---|
| 40% or more | the normal model and effort |
| 20% to under 40% | a high-effort job drops to medium on the same model; medium jobs stay |
| under 20% | the backup model at medium, only if the backup has at least 40% left (Opus to Sonnet counts as a model change) |
| both low | stop and ask the owner |

- Week under 20% left: start at the effort-down step.
- Back to normal automatically after the reset (over 40%).
- A one-line owner message on every switch, down or up.
- High effort (Astra high, Opus) is only for design and important jobs. Normal jobs run at medium (Sol medium, Sonnet medium).
- Never downgraded automatically (ask instead: wait for the reset or go anyway): design, owner `.ps1` scripts and migrations, lock moves and fences, security fixes, review.
- A switch because a budget ran out is automatic; for important jobs it needs the owner's OK.

## The reset-aware start rule

For all models. A job starts if (1) % left is at least 2x the median cost of the last 5 jobs of that type, or (2) % left is at least 1x that cost and the reset is 60 minutes away or less (if it runs out, it pauses and continues in the same session after the reset). (3) Wait for the reset only if % left is below the job's usual cost, because unused budget is lost at the reset. Never rely on the reset (full 2x needed) for: owner `.ps1` scripts, migrations, lock moves, push and PR. A job that hits the limit mid-run is logged as "paused by limit". The same rule applies to the weekly limit. It replaces the earlier "30% of the 5h window" floor.

Recorded per job: % left at start, minutes to reset, cost, limit hit mid-job, pause minutes, pass or fail, fix rounds. Reviewed at `/end-session`: tighten (2) if pauses cause breakage or extra fixes, loosen it if they never hurt. Reverted by the roster setting `reset_aware: off`; automatic switching by `switching: manual`.

## Facts already established

- `scripts/session_host.py` `compose_env()` sets 4 inert values; `docker-compose.yml` also requires `MCP_TOKEN_SECRET`, `WEBAUTHN_RP_ID` and `WEBAUTHN_ORIGIN`.
- `docker-compose.yml`, service `codex`, bind-mounts `docker/worker/env-mask` read-only over the clone's env file path. `check_clone` in `session_host.py` accepts that file only if it is empty.
- The guard hook (`.claude/hooks/`) is a Claude Code hook. It also refuses shell commands that name the env file.
- Past hand-typed runs: `runs/` is gitignored; from Git Bash, container paths need `MSYS_NO_PATHCONV=1`.
- AGENTS rule 11 keeps Codex in its container and keeps Codex-written code off the host until reviewed. "Codex as host builder" (item 2) has to settle this openly.
- AGENTS rule 13: only the owner changes `.claude/`.

## Codex product facts (from upstream `openai/codex` docs, fetched 13 Dec; you have no network)

Verify against the pinned CLI version in `docker/codex/` where you can, and mark as unverified what you cannot. The IDE extension's behaviour was not confirmed by these.

- `sandbox_mode` is `read-only`, `workspace-write` or `danger-full-access`. On Windows, `workspace-write` falls back to `read-only` when the Windows sandbox level is disabled (the default). A directory with a trust decision, trusted or untrusted, defaults to `workspace-write` when `sandbox_mode` is unset. `danger-full-access` is never downgraded.
- `approval_policy` (for example `on-request`, `never`) and `sandbox_mode` come from `config.toml`; requirements can constrain them.
- PreToolUse hooks exist (`hooks.json`, matcher plus a command hook) and can block shell and patch calls.
- Execpolicy `prefix_rule(pattern=..., decision="forbidden")` matches command prefixes only, not the exact arguments.
