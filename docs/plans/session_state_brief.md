# Brief: session state file and the launcher's locked-test check

Branch `feat/session-state`, from `github/master` (d50b9bf). Coder: Codex GPT-6.2 Sol, medium.

## Goal

One file, `runs/session/current.json`, says which builder session is working, on what model and effort, and in what
state, so Dot and the owner do not have to read STATUS to find it. And a brief that collides with a locked test is
seen before a Codex run, not after it (the miss happened twice).

## Limits

* The vault task pages, `/away-tests` and `/recover` are later PRs. Do not start them.
* Do not commit, never read `.env`, do not write under `checks/locked/`, `.claude/` or `.vibe/` (reading
  `checks/locked/` is fine), add no AI attribution lines. You have no network.
* Edit command **sources** in `shared_core/` only. The installed copies under `.claude/` stay as they are; the owner
  installs them. Say which tests fail because of that, if any.
* Stop only if a locked test expects something this brief changes to be refused or to stay absent; name the test.

## Part A: `scripts/session_state.py`

`runs/session/current.json` holds exactly: `session_id` (UUID), `surface` (`claude` or `codex`), `model`,
`effort`, `state` (`working`, `waiting`, `idle`, `closed`), `updated_at` (UTC, ISO 8601, `Z`), `idle_since` (same
format when `state` is `idle`, else null).

| Command | Effect |
|---|---|
| `start --surface S --model M [--session-id U] [--effort E]` | writes the file, state `working`. Defaults: `CLAUDE_CODE_SESSION_ID`, `CLAUDE_EFFORT`. A missing or invalid value refuses and leaves the old file |
| `set STATE [--session-id U]` | changes `state` and times; refuses if there is no valid file or the session ID differs |
| `show` | prints the file; a missing or invalid file is one line "Session state unavailable." and exit 1 |
| `check [--session-id U]` | exit 0 only if the file is valid and names this session; used by the closeout |

* Use the helpers in `scripts/session_tasks.py` (`plain`, `atomic_write`, `runs_lock`); same size limit and path rules.
* `session_tasks.py wait` sets `waiting`, `clear` sets `working`, `close` sets `closed`, when a current file exists. A
  missing or invalid current file never makes these commands fail.
* `vault_sync.py` `_live/Session.md` gets one line under the title: short session ID (8 characters), surface, model,
  effort, state. Escaped like the other values. **No line at all when the file is missing**; "Session state:
  unknown" only when the file exists and is invalid. The fallback page written after a failed update gets no line.
  (Checked: `checks/locked/vault/test_dashboard.py` has no `current.json`, so its exact page snapshots stay true.)
* `shared_core/commands/start-session.md`: run `start` right after the session plan is saved.
  `shared_core/commands/end-session.md`: run `check` before the closeout, and report a mismatch instead of closing.
  Update the generator's outputs as `scripts/shared_core.py` requires, never under `.claude/`.
* `docs/learning/dot.md`: add the file to what Dot may read, one line. `MAP.md`: name the script and the file.

## Part B: locked-test check in `scripts/launch_task.py`

Before dispatch (after the brief is read, before any record is started):

1. Collect the names the brief puts in backticks that are a repo path (contain `/` or end in `.py`, `.md`, `.ps1`,
   `.sh`, `.json`, `.toml`, `.yml`) or a command (two or more words).
2. Search every regular `.py` file under `checks/locked/` of the clone for each name, as plain text.
3. No hits: continue as today.
4. Hits: print at most 30 lines `name -> locked file:line` and the total, then a confirmation code (the first 12
   characters of the SHA-256 of the sorted full hit list), and refuse. `--locked-hits-ok <code>` continues only when
   the code matches the hits found now.
5. The launch record stores the hit count and whether a code was given.
6. `--resume` of an attempt that was already confirmed does not ask again.

## Tests and docs

* Proposed tests in `checks/proposed/session_state/`, one case per row of the table and per numbered point in Part B,
  plus: a failed `start` keeps the old file; a launch refused for hits, then a new clone commit, then the next launch
  works (no stuck record).
* One line in `docs/PLAN.md` by point 54 or 55 for each part, and what each records, how it is measured, who reviews
  it (Dot's 5-day review) and how it is reverted (AGENTS rule 15). Measures: Dot finds the session without STATUS;
  Codex runs stopped on a locked-test conflict (target 0).
* In the container use `/opt/checks/bin/python -m pytest <files>` under `timeout` and `/opt/checks/bin/ruff`; list
  what did not run.
