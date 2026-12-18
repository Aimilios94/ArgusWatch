# Brief: L1a, quick check and measured stage times (day lane, first PR)

Source: `docs/plans/day_night_lanes_design.md`, build order step 1. Branch `feat/quick-check` from `refs/remotes/github/master`. Task type: new host script with tests. Coder per routing: Codex GPT-6.2 Sol, medium (round 2 = Sol high, AGENTS rule 29). Check: Vibe on the final head; no Astra (no hook, gate, lock or security file touched).

## Smallest version that gives the owner the benefit

One new script, `scripts/quick_check.py`, run from the main checkout with `uv run --no-env-file python scripts/quick_check.py`. It never replaces the one full gate per PR on the final head, and its output ends with the line "Quick check only: the full gate per PR still runs."

1. **Quick check.** Runs `ruff check` plus `pytest` on the tests that cover what changed against `refs/remotes/github/master`. Changed set = committed changes, staged and unstaged changes, and new untracked files (not ignored ones). Renamed files count under their new path; deleted files count under their old path. For each changed source file the tests are: the changed test files themselves, plus every test file under `checks/` whose name is `test_<stem>*.py` or whose text names the file's path or module stem. A deleted source file runs the tests that name it (they should now fail or be removed with it). Result lines:
   - all selected tests and ruff pass, every changed source file has at least one test: `QUICK PASS`.
   - any failure: `QUICK FAIL`.
   - a changed source file with no covering test: print `NO TESTS FOUND: <file>` for each such file and do not print PASS; the result is `QUICK INCOMPLETE` (exit code nonzero).
2. **Measured stage times.** `quick_check.py stage start <name>` records the start (UTC) in `runs/session/stage-open.json`; `quick_check.py stage stop <name>` computes the seconds itself and appends one record. Nobody types a duration. Names used: `quick_check` (automatic), `review`, `gate`, `waiting_owner`. Start on a stage that is already open restarts it and says so; stop with nothing open prints a message, records nothing and exits nonzero.
3. **Log file.** `runs/session/stages.jsonl`, one line per record: `{"date", "branch", "head", "stage", "seconds", "result"}`. At 2000 lines the file is renamed `stages-<UTC timestamp>.jsonl` and a new `stages.jsonl` starts, so it never stops recording. A logging problem (unwritable folder, bad JSON, failed rename) prints `LOGGING FAILED: <reason>` and never changes the PASS, FAIL or INCOMPLETE result or the exit code of the check.
4. **Report.** `quick_check.py report` reads `stages.jsonl` and all `stages-*.jsonl` files and prints seconds per stage per branch plus the waiting share (waiting_owner divided by the sum of all stages).

Runs only in the main checkout, on reviewed code; Codex runs its own tests in its container, not this script.

## PR order (most time saved first)

1. **L1a: this script.**
2. **L1b: gate cleanup**, its own small PR (brief to follow): at gate start remove only leftover gate containers (label `arguswatch.gate`) whose own gate is no longer running. Touches the gate: Astra check, opens as Draft.
3. **L1c: mutation rule text** (AGENTS rule 20, PLAN 33), after L2 can run full mutation at night.

## Left out on purpose

- Night queue, night runner, morning report, reruns, flaky list, nightly fixes: L2.
- `/away-tests` and draft fixes: L3. Workflow review page and open-findings closeout check: L4.
- Automatic start and stop of the review and gate stages (needs edits to `session_host.py`): later; for now the builder calls `stage start` and `stage stop`.
- Day mutation sampling for risky code: L1c.
- Any change to the gate, review, hooks, locked tests, `.claude/` or `.vibe/`.

## Approved behaviour that must not change

One full gate per PR on the final head. All existing tests pass unchanged (the summary says whether any broke; target 0). No gate or review check reads `runs/session/stages*.jsonl`.

## Limits and stop conditions

- Stop only if a locked test expects a new file under `runs/session/` to be refused.
- Stop only if a locked test expects every script in `scripts/` to be absent from `MAP.md`; otherwise add its `MAP.md` line in the same PR.
- Check each of these against the locked tests before launching (builder does this).
- The 2000-line limit gets tests with a realistic 50-line file, a file at exactly 2000 lines, and one over the limit (L-20261215-02).

## Tests, mutation, report

Proposed tests in `checks/proposed/quick_check/` (never the locked folder), each failing on the old head and passing on the new: selection from a temp git repo (committed, staged, unstaged, untracked, renamed, deleted source file, test-only change); `NO TESTS FOUND` and INCOMPLETE with no PASS line; PASS and FAIL lines and exit codes; stage start and stop measured (fake clock), restart and stop-with-nothing; rotation at 2000 lines with a new file started; logging failure leaves the result and exit code unchanged; report reads old files and computes the waiting share. Mutation script at least 90% of non-equivalent mutants, mutant count with the score. Four-line summary and `## Usage` block, including whether earlier tests broke.

## Learning hook (AGENTS rule 15)

Records: `runs/session/stages*.jsonl` (local, no secrets, no logs), summarized per PR in the run summary; a `fix-rounds.md` row per round (task type, model, effort, round, cause, result). Measured by the owner's waiting share per PR, before and after (baseline from the first PRs that record it). Reviewed in the 5-day workflow review. Revert: delete the script and its `MAP.md` line.
