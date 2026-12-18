# Brief: session state, round 3 (simplify, not patch)

Branch `feat/session-state`, start head 0dca233 (full SHA from the launcher). Coder: Codex GPT-6.2 Sol, high.
The launcher locked-test check is gone from this branch (it lives on `feat/locked-test-check` at 79cca53; do not
touch it). Baseline at 0dca233 in the container: 675 passed, 2 skipped (locked vault, launcher, step 5 launcher and
worker, shared_core, plus the proposed session-state tests). If your baseline differs, stop.

This is round 3 (nothing was coded in the first attempt at it; AGENTS rule 29). The independent re-check of 79cca53 found variants of the same problem
(session files written in several places, without one lock, with identity missing from the closeout input). So do not
patch five spots: change the design as below. "Re-check findings" 4 to 8 are the numbers of that report. The older
"finding 4" (a directory swapped for a link between the path check and the write) stays a known limit; do not work
on it and do not make it worse.

## Limits

* Do not commit, never read `.env`, no network, nothing under `checks/locked/`, `.claude/` or `.vibe/` is written
  (reading `checks/locked/` is fine), no AI attribution lines.
* Edit command **sources** in `shared_core/` and regenerate `docs/generated/` (`scripts/generate_core.py --write`);
  installed copies under `.claude/` stay.
* New or changed tests go in `checks/proposed/session_state/` only. Never change a test to make it pass.
* Stop only if a locked test expects something these points change to be refused, or to stay absent. Known ones:
  `checks/locked/vault/test_dashboard.py` refuses a closeout file with any field outside the fixed schema (so no new
  field), and a `close` call without `--session-id` must behave as today. If any point cannot be built as written,
  stop and say which, before coding.

## Design (points 1 to 6)

1. **One state file.** `runs/session/current.json` holds the session identity and the relay counts (a `relays`
   object: total and per-result counts for this session, and a lifetime part). Remove `runs/session/relays.json` and
   every use of it. The `relay` and `relays` commands stay (same names and meaning; `relays --session` still reports
   the session's counts).
2. **`current.json` is the only authoritative file, and its atomic replace is the commit point.** Under the
   writer lock: read, build the whole new content in memory, check every limit (file size 64 KiB, field lengths,
   count ceilings so no integer grows without bound), write a temp file in the same folder, replace in one step. A
   failure leaves the old file untouched and exits non-zero with one clear line. An operation that must also touch
   another file (dated closeout, input cleanup, the aside copy) orders its steps so that every step before the
   commit point is harmless to repeat and every step after it is cleanup. A failure at any step leaves a state the
   next call recovers from. (Re-check findings 5 and 6.) Close, in order:
   1. under the lock, check that the session ID is the registered one and the input is valid;
   2. record the chosen dated closeout name in `current.json` (atomic replace, state stays working), so a retry
      reuses it even after midnight;
   3. write that dated closeout file (atomic; writing the same content again is safe);
   4. atomically replace `current.json` with state closed (the commit point);
   5. delete this session's input file (a failure here is only a warning).
   Repeating `close` for the same session reuses the same dated closeout file; never two closeouts for one session.
   A later `close` deletes leftover input files only for sessions already recorded as closed (keep a bounded list of
   closed session IDs in `current.json`), never another session's file.
3. **Per-session closeout input** (section "Closeout input" below).
4. **Same session ID again keeps its counts.** `start` with the registered ID refreshes state and times only; counts
   rotate only when the ID changes (re-check finding 8).
5. **A corrupt state file never leaves the owner stuck.** `start` treats an unreadable, oversized, malformed,
   duplicate-key or unrecognised `current.json` as corrupt: it COPIES it to `current.json.corrupt-<UTC timestamp>`
   (kept, never deleted), warns naming the copy, then atomically replaces `current.json` with a fresh registration,
   relay counts marked unknown. If the copy fails, stop and change nothing. If the replace fails, the corrupt file is
   still in place and the next `start` repeats the recovery. `close`, `check` and `set` with no valid registered file
   say plainly "run `session_state.py start` first". The summary must state that a corrupt file is kept, never
   deleted.
6. **Duplicate JSON keys are refused** wherever session files are read (state file and per-session closeout input),
   so an ambiguous file counts as corrupt (re-check finding 7).

## Closeout input (the owner approved this in place of "ID inside the file")

* The builder's closeout input is `runs/session/close-input-<session-id>.json`. No new field in the file.
* The session ID must be a valid UUID (the same format `start` accepts) before it is used in any filename, so it
  cannot point to another folder.
* `session_tasks.py close --file <path> --session-id U` takes only that exact name for U, and under the lock
  refuses unless U is the currently registered session (re-check finding 4 and the stale-closeout finding).
* With `--session-id`, the old shared path (`runs/session/close-input.json`) is never read or written. The old path
  works only for calls without a session ID, exactly as the locked tests require.
* `/end-session` (source `shared_core/commands/end-session.md`) always writes the per-session file and always
  passes `--session-id`.
* After a successful close, delete that session's input file. A failed close keeps it.

## Tests

Add a failure-injection test at every step of close (including a failure after the dated file and before the
commit point, and after the commit point) and of recovery, plus the midnight case (retry after the date changes
reuses the first dated closeout). For each re-check finding 4, 5, 6, 7, 8, and for each bullet above, add a test with the exact input from the Astra
report (below) that fails on the 79cca53 source and passes after your change. To prove it fails, run the new test
against a temporary copy of the 79cca53 scripts (`git show 79cca53:scripts/session_state.py` and
`scripts/session_tasks.py`, which still exist in the clone's history) and report which tests failed there. Also add one
case over each limit.

Inputs from the report: (4) start A, check A, start B; B writes its close payload with next_session "B plan", A writes
"A plan" to the same shared path; B's close saved "A plan". (5) `relays.json` containing KEEP blocks the next start.
(6) a failed second save leaves B registered with A's counts; relay counts of 4,300 decimal nines overflow integer
conversion; a 65,363-character model makes `current.json` 65,536 bytes and a later close fails after the dated save.
(7) `"session_id":"bad",` inserted after the opening brace of `current.json` before the real one. (8) start A, relay
ok, start A again: the session count must stay 1.

## Mutation check (rule 20; at least 90% of non-equivalent mutants)

Use the tracked script `scripts/mutation/session_state_mutation.py` on trusted main's branch
`chore/records-2026-12-18b` (copy from the repo path the launcher names in the prompt, or from the clone's
`runs/session-round2/mutation.py`, which has the same content). Copy it to `runs/session-round3/mutation.py` and adapt
the sites: the launcher parts (`locked_hits`, `launch_task`) no longer exist, so drop them; keep `vault_sync.py`,
`session_tasks.py` and `session_state.py` sites, and add sites for every line you add or change, so the total stays
about 200 or more. Same seed (20261218). The script now has a per-mutant timeout and stops with a message if
zombie processes pile up. If it stops that way, report it; do not work around it. Run it with `--workers 2`.
Report count and score together, before and after test strengthening, with the script path.

## Report

Four-line summary and `## Usage` block (under 12,000 characters), `- Mode: normal`, in the run folder the launcher
names. Result line: which re-check findings are fixed, test counts (container), mutation score. Open items: anything
not run (host gate, Windows, live), and any locked-test conflict.
