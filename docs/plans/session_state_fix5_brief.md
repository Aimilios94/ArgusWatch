# Brief: session state, restore the approved recovery behaviour

Branch `feat/session-state`, start head 2abfeec (full SHA from the launcher): the previous fix run's work plus a merge
of `github/master`. Coder: Codex GPT-6.2 Sol, medium. Corrective run, owner-approved.

## Why

The previous run (one shared reader for `current.json`) made every writer refuse on an unreadable file. That broke
19 earlier proposed tests and two behaviours the owner had already approved. Restore them. Do not change the shared
reader or the three-result idea; change only how the commands use it.

## Approved behaviour that must not change

* The 19 earlier proposed tests that fail at 2abfeec must pass unchanged. Run the whole proposed set and the locked
  vault, launcher, step 5 launcher and worker, and shared_core suites first, and list the failing tests.
* A missing `current.json` still lets the legacy `close` through (locked vault tests).
* `close` (both kinds), `check`, `set` and `relay` refuse when `current.json` is unreadable and change nothing, with
  the shared "run `session_state.py start` first" line.
* `show`, `relays` and the vault session line say "unavailable" and never crash.
* A corrupt file is kept, never deleted.

## What to change

1. **`start`** on an unreadable `current.json`: if it is a regular file whose bytes can be read, COPY it to
   `current.json.corrupt-<UTC timestamp>`, warn naming the copy, then atomically replace `current.json` with a
   fresh registration, relay counts marked unknown. If it cannot be read or copied (permission or I/O error, a link,
   not a regular file), refuse, change nothing and print exactly what the owner should do (restore access, or move
   the entry aside by hand, then run `start` again). If the copy fails, stop and change nothing; if the replace
   fails, the corrupt file is still in place and the next `start` repeats the recovery.
2. **`wait` and `clear`**: edit the task list as before. If `current.json` is valid, update the builder status as
   before; if it is unreadable or missing, skip the builder status and print a one-line warning on stderr.
3. Keep everything else from the previous run: `close`, `check`, `set` and `relay` refuse; display commands say
   unavailable.
4. Update the recovery wording in `docs/learning/dot.md` and `shared_core/commands/start-session.md` and regenerate
   `docs/generated/` so they describe point 1 and 2 (start recovers by copying aside; the owner is never stuck unless
   the file cannot be read or copied).

## Tests

* The 19 earlier tests pass unchanged. If one of them conflicts with points 1 to 3, STOP and name it; do not edit it.
* Of the 27 new tests from the previous run, change only those that expect `start`, `wait` or `clear` to refuse where
  points 1 and 2 say otherwise. List each changed test with a one-line reason in the summary. All others stay
  unchanged.
* Add tests for: `start` recovery (copy kept, fresh registration, counts unknown), each of the refuse-and-change-nothing
  cases of point 1 (permission or I/O error on read, on copy, a link, a non-regular file), a failed replace repeating
  on the next `start`, and `wait` and `clear` with a valid, an unreadable and a missing file. Each new test fails on
  2abfeec and passes after.

## Limits

* Do not commit, never read `.env`, no network, nothing under `checks/locked/`, `.claude/` or `.vibe/` is written
  (reading `checks/locked/` is fine), no AI attribution lines.
* Edit command sources in `shared_core/` and regenerate `docs/generated/`.
* New or changed tests go in `checks/proposed/session_state/` only. Never change a test to make it pass, except the
  named 27-set ones above.
* Stop only if one of the 19 earlier tests or a locked test expects `start` on an unreadable file to refuse, or
  `wait`/`clear` to refuse; name it.

## Mutation

Use the tracked script `scripts/mutation/session_state_mutation.py` (copy to the clone's `runs/session-round3/`; adapt
sites for the changed lines; seed 20261218; `--workers 2`; at least 90% of non-equivalent mutants; the zombie guard
stops it, report and do not work around). Report count and score.

## Report

Four-line summary and `## Usage` block (under 12,000 characters), `- Mode: normal`. Result line: the 19 tests
passing, the changed tests with reasons, new test counts, mutation score. Open items: anything not run. State
whether any earlier test broke (target 0).
