---
description: Review and gate a branch for its PR: fetch into the Codex clone, worker review, host gate, receipt
argument-hint: <branch> [--docs-only]
---
<!-- generated, do not edit | schema=1 | sha256=ddb5454443d81b31e90e9e5f46494317be696aacc82873c603baa10b4676ad8c -->
Review and gate `$ARGUMENTS` for its PR (PLAN 54). Commit STATUS and every log row before review. The head you gate is the head you push.

1. Run `uv run --no-env-file python scripts/github_base.py` from the main checkout and require all three base checks to pass. Preconditions: on the branch in `C:\Projects\ArgusWatch`, `git status --short` empty, note the head sha.
   Codex-written code has not run on the host yet (it runs on the host only after its review).
2. Clone sync: if the clone has the branch checked out,
   `git -C C:/Worktrees/ArgusWatch-codex fetch -q C:/Projects/ArgusWatch <b>` then `merge -q --ff-only FETCH_HEAD`;
   otherwise `fetch -q C:/Projects/ArgusWatch <b>:<b>`. The clone tip must equal the head sha, its status empty.
3. Review (skip with `--docs-only`): `uv run --no-env-file python scripts/worker_review.py --branch <b> --commit <sha>`.
   - REVIEW CLEAN (lows only): log each low as fixed, accepted or false positive; go to 4.
   - A medium or high: stop. Real → a fix round by the task's coder from the session plan (Claude in Claude-led
     work, Codex only when the plan names it), then back to 2 with the new head; at most 2 rounds (rule 10).
     False positive → ask the user to accept it by name:
     `--accept-finding "<file:line>"` exactly as in `runs/host/<sha>/review.json`.
4. Gate from trusted main. Without lock moves, run
   `uv run --no-env-file python scripts/session_host.py gate --branch <b> --full`
   with `--accept-finding "<loc>"` for each finding the user named or `--docs-only` for a PLAN 52 closeout.
   For lock moves the owner runs every `scripts/approved_gate.py` command (AGENTS rule 30). You never run `prepare`,
   `approve`, `bind` or `execute`, directly, through a script file or through any wrapper. Show the owner the exact
   `prepare` command, with real paths and the reviewed head and no placeholders, and say for each later step who runs it:
   `uv run --offline --no-sync --no-env-file python scripts/approved_gate.py prepare --branch <b> --move <src>:<dst>`
   with one `--move` per file, `--replace` immediately after each replacement, and `--accept-finding "<loc>"` for each
   finding the user named. The owner runs it and gives you the pending ID, the rendered operations and the full gate
   argv; put them verbatim in the one rule 2/14 approval question. After the owner's yes the owner runs
   `uv run --offline --no-sync --no-env-file python scripts/approved_gate.py approve --id <id> --quote "<words>"` with the owner's exact words (or Dot's exact quote of them, AGENTS rule 12).
   You run the rendered moves and commit only those moves; the owner runs
   `uv run --offline --no-sync --no-env-file python scripts/approved_gate.py bind --id <id>`. You repeat clone sync for the lock commit; the owner then runs
   `uv run --offline --no-sync --no-env-file python scripts/approved_gate.py execute --id <id>`.
   An exact lock commit reuses the parent's completed clean review or findings accepted by name.
   Execution runs both gate halves on the lock commit and writes its receipt.
   If the host gate requires a review of the lock commit, return to step 3 and review that commit before retrying execution.
   If the branch or scope changes, prepare a new record and get fresh approval.
5. Done when `runs/host/<sha>/full_gate.json` exists for the head and its line starts with `GATE PASS`.
   Report the review line, the gate line and any accepted findings. Push and PR only after the user's yes. Use `gh pr create --body-file` with a real description. Apply AGENTS rule 27 to commits, PRs and comments.
6. Tracking: write one row for `docs/learning/skills.md` (date, branch, head, review rounds, fix rounds,
   accepted findings, gate result, scratch .sh used, failure and its step, minutes) into the run summary;
   `/end-session` adds it to `skills.md` (a PLAN 52 status file), so the gated head stays the pushed head.
