# Brief: relay count (addition to the session state work)

Branch `feat/session-state`, on top of 81c72cd. Coder: Codex GPT-6.2 Sol, medium.

## Goal

Count how often Dot tried to relay to the builder, and how many tries were blocked by a missing or stale session
ID (target zero).

## Limits

* Same limits as the first brief: no commit, never read `.env`, nothing under `checks/locked/`, `.claude/` or
  `.vibe/`, no network, no AI attribution lines.
* Dot stays read-only on the project: Dot does not run this command. Dot states its tries in its next message and
  the builder records them.
* Stop only if a locked test expects something this brief adds to be absent or refused; name the test.

## What to build

| Command of `scripts/session_state.py` | Effect |
|---|---|
| `relay ok` | adds one record `{utc, result}` to `runs/session/relays.json` |
| `relay blocked-missing` / `relay blocked-stale` | same, with that result |
| `relays` | prints total, blocked-missing, blocked-stale; a missing file is all zeros; an invalid file is "Relay count unavailable." and exit 1 |

* Same helpers, path rules, size limit and lock as `current.json`. A full or invalid file refuses and is left as
  it is. `relay` needs no current file and no session ID.
* `docs/learning/dot.md`: one line: each relay message says how many tries came before it and why each was blocked
  (no session ID in `current.json`, or a stale one).
* `shared_core/commands/end-session.md`: the closeout runs `relays` and reports the three numbers. Regenerate
  `docs/generated/`, never `.claude/`.
* The `docs/PLAN.md` line added by the first brief names this count: recorded in `runs/session/relays.json`,
  target zero blocked, reviewed in Dot's 5-day review, reverted by removing the two commands.
* Proposed tests in `checks/proposed/session_state/`, one case per table row and per refusal.
* In the container use `/opt/checks/bin/python -m pytest <files>` under `timeout` and `/opt/checks/bin/ruff`; list
  what did not run.
