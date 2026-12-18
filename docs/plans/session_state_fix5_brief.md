# Brief: session state, restore the approved recovery behaviour

Branch `feat/session-state`, start head 2abfeec (full SHA from the launcher): the previous fix run's work plus a merge
of `github/master`. Coder: Codex GPT-6.2 Sol, medium. Corrective run, owner-approved.

## Why

The previous run (one shared reader for `current.json`) made every writer refuse on an unreadable file. That broke
19 earlier proposed tests and two behaviours the owner had already approved. Restore them. Do not change the shared
reader or the three-result idea; change only how the commands use it.

## Approved behaviour that must not change

* The 19 earlier proposed tests that fail at 2abfeec: 14 must pass unchanged. Exactly five are changed, as listed in
  "The five earlier tests" below, and no other earlier test is edited. Run the whole proposed set and the locked
  vault, launcher, step 5 launcher and worker, and shared_core suites first, and list the failing tests.
* A missing `current.json` still lets the legacy `close` through (locked vault tests).
* `close` (both kinds), `check`, `set` and `relay` refuse when `current.json` is unreadable and change nothing, with
  the shared "run `session_state.py start` first" line.
* `show`, `relays` and the vault session line say "unavailable" and never crash.
* A corrupt file is kept, never deleted.

## The five earlier tests (owner-approved changes; change nothing else in them, delete or weaken nothing)

1. `test_unreadable_source_cannot_be_replaced_without_copy` and `test_start_never_archives_a_linked_current_file`:
   expect this exact single line on stdout, stderr still empty:
   `Could not copy corrupt current.json. Close any program using it and run start again. If it still fails, rename runs/session/current.json and run start again.`
   Their checks that nothing is changed or archived stay. `start` prints exactly that line in both cases.
2. `test_dashboard_edits_update_current_state[invalid]`: only the legacy `close` part changes, to expect the refusal
   (shared "run `session_state.py start` first" line) with the input and the state untouched. Its `wait` and `clear`
   checks stay as they are.
3. `test_vault_renders_one_escaped_line_only_for_existing_file` and `test_unreadable_current_leaves_dashboard_usable`:
   only "unknown" becomes "unavailable" for unreadable state (`Session state: unavailable`). Everything else stays.

If any other earlier test conflicts, do not edit it: collect ALL conflicts first, then stop and report them in one list.

## PLAN point 54

`docs/PLAN.md` point 54 must be byte-identical to its text on `refs/remotes/github/master` (restore it:
`git show refs/remotes/github/master:docs/PLAN.md`). Move the two session-state bullets (builder session state, and
the launcher locked-test check if it is still there; it moved to `feat/locked-test-check`, so drop that one) into a
new numbered point 60 after point 59, titled "Builder session state (18 Dec 2026)", keeping the same facts and the
learning-hook words (what is recorded, how measured, who reviews, how reverted). Run
`scripts/lesson_evidence.py --base <github/master sha>` and report the result; lesson L-20261213-06 must stay applied.

## Clarifications after the second stop (owner's words win; no extra earlier test is edited)

* `relay` on an unreadable `current.json` refuses "as now": it keeps printing `Relay count unavailable.` The shared
  "run `session_state.py start` first" line applies to `close` (both kinds), `check` and `set` only. The 18 `relay`
  cases of `test_relay_counts.py` and the `relay` expectation of `test_current_reader.py::test_state_writers_preserve_unreadable_state_and_task_list` stay unchanged.
* The long instruction line (see "The five earlier tests", item 1) is printed only where the two approved tests need
  it: `start` refusing because the existing `current.json` cannot be READ (permission or I/O error) or is a link or not
  a regular file. Where the bytes were read but the COPY or the archive destination fails, keep the existing short
  line `Could not copy corrupt current.json.` so the four tests
  `test_recovery_keeps_original_until_copy_and_replace_succeed[copy]`, `[archive]`,
  `test_recovery_refuses_an_unsafe_archive_destination` and
  `test_failed_archive_copy_closes_temporary_file_before_removal` pass unchanged.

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

* 14 of the 19 earlier tests pass unchanged; the other five change only as listed above. Any further conflict: collect them all and stop with one list.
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
* Stop only if a locked test conflicts, or an earlier test outside the five conflicts; name them all in one list.

## Mutation

Use the tracked script `scripts/mutation/session_state_mutation.py` (copy to the clone's `runs/session-round3/`; adapt
sites for the changed lines; seed 20261218; `--workers 2`; at least 90% of non-equivalent mutants; the zombie guard
stops it, report and do not work around). Report count and score.

## Report

Four-line summary and `## Usage` block (under 12,000 characters), `- Mode: normal`. Result line: the 19 tests
passing, the changed tests with reasons, new test counts, mutation score. Open items: anything not run. State
whether any earlier test broke (target 0).
