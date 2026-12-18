# Brief: session state, fix round 2

Branch `feat/session-state`, start head 1b1485a (full SHA from the launcher). Coder: Codex GPT-6.2 Sol, medium.
This is the second and last automatic fix round (AGENTS rule 29).

## Goal

Fix seven of the eight findings of the independent check (Astra, FAIL 8) on the session-state work. Finding 4 stays a
known limit (owner: review 24 Dec); do not work on it, and do not make it worse (same helpers, same order of calls).

## Limits

* Do not commit, never read `.env`, do not write under `checks/locked/`, `.claude/` or `.vibe/` (reading
  `checks/locked/` is fine), no network, no AI attribution lines.
* Edit command **sources** in `shared_core/` and regenerate `docs/generated/`; installed copies under `.claude/` stay.
* New or changed tests go in `checks/proposed/session_state/` only. Never change a test to make it pass; a locked
  test that now fails means stop (below).
* Change nothing outside the files named below unless a finding needs it; say which file and why in the report.
* Stop only if a locked test expects a dispatch to go ahead (or a refusal to stay absent) in a case a fix below
  changes; name the test. Before starting, run the locked launcher, worker, vault and shared-core tests and keep the
  result as your baseline; run them again at the end.

## Findings to fix

1. **High, `scripts/locked_hits.py`, `scripts/launch_task.py`**: the scanner only reads backtick spans. Extract path
   tokens independently of markup, line suffixes (`:22`) and enclosing commands (`Run python scripts/x.py.`), so
   "Edit scripts/launch_task.py.", "Edit `scripts/launch_task.py:22`." and "Run `python scripts/launch_task.py`."
   all find the same hits as the plain backtick form.
2. **High, `scripts/locked_hits.py`, `scripts/task_state.py`**: a locked test that cannot be read (for example
   st_nlink above 1) counts as clean, and a missing locked folder returns an empty list. An incomplete scan must
   refuse the dispatch (or scan verified regular files of the approved commit). Keep the link refusal.
3. **Medium, `scripts/locked_hits.py`**: the console printed brief text and outside paths as names. Show only safe
   identifiers (a path under the repo or a plain name); redact anything else, keep the location and the refusal.
4. Not in this round.
5. **Medium, `scripts/session_state.py`**: `start` replaces an unrecognised `current.json` without a word. Refuse with
   a clear recovery message (keep the bad file) unless it is a valid file from this tool; normal rotation of valid
   sessions stays.
6. **High, `shared_core/commands/end-session.md`, `scripts/session_tasks.py`, `scripts/session_state.py`**: a stale
   closeout can close a different builder. Verify the expected session UUID under the session lock before saving
   either closeout file for a builder closeout. Legacy dashboard use stays possible.
7. **Medium, `scripts/session_state.py`, `scripts/session_tasks.py`**: `relays.json` stops accepting writes at its
   size limit. Keep the limit, and roll up or archive counts before reaching it (totals stay right), and reset the
   per-session part at session start.
8. **Low, `shared_core/commands/start-session.md` and the generated copy**: "the same script's" now points to
   `session_state.py`. Name `scripts/session_tasks.py` explicitly for `now`, `done`, `wait` and `clear`; regenerate.

Each fix gets a test with the exact input from the finding (use the finding's inputs, not made-up small ones; add one
case over each limit).

## Mutation check (AGENTS rule 20; owner: same mutants and seed, at least 90%)

The earlier mutation script was written in `/tmp` and is gone. The earlier set is recorded in
`runs/task-launcher/a93012d461464f168271145afa5458db/summary.md`: 128 single-site mutants over `session_state.py`
(52), `locked_hits.py` (33), `launch_task.py` (18), `session_tasks.py` (8) and `vault_sync.py` (17), score 127/128.
Do this:

* Write the script to `runs/session-round2/mutation.py` (inside the repo's run folder, untracked) so the builder can
  rerun it; use a fixed seed (report it) and a temporary copy outside the repo tree.
* Re-create the same 128 sites, then add sites for every line you add or change (about 260 mutants in total is the
  target; report the count). Run the proposed tests plus the locked tests of each mutated file.
* Score at least 90% of non-equivalent mutants; fix real survivors in the tests (not the source) and rerun them;
  list equivalent survivors with a reason each.
* Report count and score together, before and after, and the script path.

## Report

Four-line summary and `## Usage` block (under 12,000 characters), `- Mode: normal`, in the run folder the launcher
names. Result line: which findings are fixed, test counts, mutation score. Open items: anything not run (host gate,
Windows, live), and any locked-test conflict.
