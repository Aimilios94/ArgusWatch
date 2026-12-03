# MAP

One line per folder: what is there and where to look. Only paths that exist.
Entries marked (local) are git-ignored and skipped by the path check. From MVP item 17, CI fails if any other path here is missing.

- `AGENTS.md`: stack, rules, test command, pointers. Read first.
- `DECISIONS.md`: locked decisions and the log of changes.
- `docs/PLAN.md`: the full plan, the source of truth. Open only the section a pointer names.
- `docs/STATUS.md`: where the build stands, the next step, what waits for the user. Written by /end-session, read by /start-session.
- `docs/plans/`: one approved plan per build week (`week1-foundation.md`).
- `backend/app/agents/cards/`: role cards (orchestrator, coder, reviewer).
- `checks/locked/`: approved tests. Never write here. Week 1: `stack/`, `worker/`, `boot/`; `nightly/` for the night review.
- `checks/proposed/`: tests waiting for the user's approval, one folder per feature.
- `scripts/`: build helpers; `nightly_review.py` + `nightly_review.cmd` are the 02:00 read-only night review.
- `.claude/`: Claude Code project settings, the path guard hook, the GitHub MCP header helper, and `commands/` (/start-session, /end-session).
- `.vibe/`: Vibe project config (the Coder's fences).
- `runs/` (local): one folder per task run, each with a 5-line `summary.md`; `runs/nightly/` holds the night reviews and `state.json` (last reviewed commit per branch).
