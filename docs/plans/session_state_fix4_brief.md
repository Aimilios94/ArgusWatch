# Brief: session state, one shared reader for current.json

Branch `feat/session-state`, start head dd98b11 (full SHA from the launcher). Coder: Codex GPT-6.2 Sol, medium.
Small fix inside round 3 (owner-approved), not a new design round.

## Problem

Vibe found a medium on dd98b11: in `scripts/session_tasks.py` (`edit`, legacy `close` without `--session-id`) a failed
read of `current.json` is treated as "no builder", so a corrupt file lets the legacy close go through and skips the
new stale-builder guard. Other readers of `current.json` may have the same gap.

## What to build

1. One shared reader for `runs/session/current.json` (in `scripts/session_state.py`) with exactly three results:
   **missing** (no file), **valid** (the parsed, schema-checked data) or **unreadable**. Unreadable covers broken
   JSON, duplicate keys, wrong schema, over the size limit, a link or non-regular file, invalid UTF-8, and permission
   or read errors.
2. Missing: the legacy `close` without `--session-id` still works, as the locked vault tests require. Unreadable:
   `close` (legacy and with `--session-id`) refuses and changes nothing, with the line
   "run `session_state.py start` first" (the same wording already used for a missing registration; one constant).
3. Find every place that reads `current.json` (search `scripts/`, `shared_core/`, `docs/generated/`, the vault
   renderer) and make each use this reader, so the same gap cannot exist elsewhere. Decide per reader and keep it
   simple: writers and `close` refuse on unreadable; display-only readers (`show`, the vault session line, the
   relay report) show "unavailable" and never crash. List every place, and what each does for the three results,
   in the summary.
4. A test for each unreadable case (broken JSON, duplicate keys, wrong schema, over the size limit, a permission or
   read error) that fails on dd98b11 and passes after. Run the new tests against a temporary copy of the dd98b11
   scripts (`git show dd98b11:scripts/session_state.py` and `scripts/session_tasks.py`) and report which failed there.
   Add a test that a missing file still lets the legacy close through.

## Limits

* Do not commit, never read `.env`, no network, nothing under `checks/locked/`, `.claude/` or `.vibe/` is written
  (reading `checks/locked/` is fine), no AI attribution lines.
* Edit command sources in `shared_core/` only if a command text changes, and regenerate `docs/generated/`.
* New or changed tests go in `checks/proposed/session_state/` only. Never change a test to make it pass.
* Stop and show only if a locked test expects an unreadable `current.json` to be tolerated (name the test). A
  missing file must keep working.
* Run the locked vault, launcher, step 5 launcher and worker and shared_core suites plus the proposed session-state
  tests (baseline at dd98b11 first; stop if it does not match: 739 passed, 2 skipped in the three batches).

## Mutation

Run the changed lines through the tracked script `scripts/mutation/session_state_mutation.py` (copy to
`runs/session-round3/mutation.py` is already in the clone; adapt the sites for the new reader), seed 20261218,
`--workers 2`, at least 90% of non-equivalent mutants; report count and score. If the zombie guard stops it, report
it; do not work around it.

## Report

Four-line summary and `## Usage` block (under 12,000 characters), `- Mode: normal`, in the run folder the launcher
names. Result line: the unreadable cases fixed, the list of reader places, test counts, mutation score. Open items:
anything not run (host gate, Windows, live).
