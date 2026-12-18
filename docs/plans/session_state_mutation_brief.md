# Brief: mutation check of the session state work (AGENTS rule 20)

Branch `feat/session-state`, head 638faea. Coder: Codex GPT-6.2 Sol, medium.

## Task

Mutate the code the proposed tests in `checks/proposed/session_state/` cover, one change at a time, on a temporary
copy outside the repo tree, and report killed and survived:

* `scripts/session_state.py` and `scripts/locked_hits.py` (whole files);
* the lines this branch added or changed in `scripts/launch_task.py`, `scripts/session_tasks.py` and
  `scripts/vault_sync.py` (`git diff d50b9bf -- <file>`).

Run the proposed tests plus the locked tests of each mutated file. Cap: about 120 mutants, spread over all five files.

## Then

* For each surviving real gap, add or tighten a test in `checks/proposed/session_state/` and rerun those mutants.
  List equivalent survivors with a reason each.
* Change nothing outside `checks/proposed/session_state/`. If a survivor shows a bug in the source, do not fix it:
  report the input and the wrong result.
* No commit, no network, never read `.env`, nothing under `checks/locked/`, `.claude/` or `.vibe/`.
* Report the score before and after as killed/total, the equivalent count, the script's path and what did not run.
