---
description: End an ArgusWatch build session: check consistency, write docs/STATUS.md, update memory, commit and push with the user's OK, then summarise
---
<!-- generated, do not edit | schema=1 | sha256=f8679f37ef53a26479872996ac5da9c170585563f8352966383909f8f57a2a9d -->

End of a build session. Do these steps in order.

1. **Check consistency.**
   - `docs/STATUS.md`, `DECISIONS.md`, `AGENTS.md` and `MAP.md` must match each other and what was done this session: no stale information, no mismatches.
   - Every path in `MAP.md` must exist, except entries marked (local).
   - Every change agreed this session must be in the `DECISIONS.md` Changes table.
   - `docs/PLAN.md` is the only master plan. If a rule changed this session (in `AGENTS.md`, a role card, a command, the hook or settings, or a `DECISIONS.md` row), check that `docs/PLAN.md` says the same; if it doesn't, update it in the same PR and list the fix.
   - Fix anything out of date and list each fix. Never edit `checks/locked/`, `.env`, `.claude/` or `.vibe/`. List any needed change to a fenced path for the owner. Prepare Claude command changes in `shared_core/commands/` for the owner to install.
2. **Write `docs/STATUS.md`**, at most 30 lines:
   - first, at the top, a "For me" box (PLAN point 43): exactly 5 plain lines for the user, no jargon: where we are; what's next; what waits for you; costs this week; open risks
   - date
   - what was done
   - current branch and open PRs
   - next step
   - open questions
   - anything waiting for the user's approval
3. **Write `docs/LESSONS.md`** (create it the first time, and add it to `MAP.md` in the same commit):
   - Add at most 3 lessons from this session, one line each: date · what happened · what to do next time. Only lessons that change how a later task is done; skip one-offs.
   - Never secrets, keys, full logs or private file contents.
   - Merge a lesson into an existing line instead of repeating it. Keep the file under 60 lines; past that, list the oldest lines under WAITING FOR YOU for the user to prune.
   - Classify and tag each new or materially revised lesson. Record the approved landing or a concrete reason and next-review date using `shared_core/lessons/index.md`. Review previous pending IDs and refresh any expired disposition.
   - With no new lessons or pending changes, leave the log unchanged and still run the check.
   - Claude Code owns classification and validation. Codex links implementation evidence and does the same closeout in a pilot. Vibe checks the claimed changes and regressions in the supplied diff and reports findings. Dot relays exact owner approvals and reports omissions from supplied evidence.
4. **Learning harvest** (`docs/learning/`, PLAN v2 point 23). Capped: at most 3 new lines per file per session; every file stays under 150 lines (past that, list the oldest lines under WAITING FOR YOU for approved archival). Names and short facts only. Learning logs exclude secrets, private content and full logs.
   - `findings.md`: each real bug or false positive this session: bug, type, who caught it, fix.
   - `skill-candidates.md`: count repeated procedures; at 3, mark "draft due" (a draft needs the user's OK).
   - `role-notes.md`, `routing.md`: only what changed (a model or effort that worked or didn't).
   - `approvals.md`: each approval question this session: recommendation, decision, outcome (update earlier outcomes).
   - `expertise/codex.md` after each Codex run, `expertise/reviewer.md` when `findings.md` got a new bug type (40 lines / 3,000 characters each).
   - `process.md`: each promotion (expected effect; measured after 3–5 runs; revert if no gain) and each HARNESS CHANGES line (step 8).
   - `process.md`: one line with this session's shared-core counts from the `core-events.jsonl` files under `runs/`: checks with drift, missed stale files (target zero) and owner-pending copies.
     Copy the same compact totals into the run summary.
   - `seeds.md`: a row for every plan item added this session (which build data seeds it, where it is collected, since when); update the Data cell when a component gets its first data.
   - `mcp.md` (from week 3, when agents use the MCP server): one row per session from the MCP call log: calls and errors per tool, fence refusals, cut results and `read_more` calls, git call time (median / max ms: is the per-call metadata copy too slow?), unused tools. Counts and tool names only. Changes to tools or limits are proposals (tests and the user's yes), never edits here.
   - `dot.md`: if Dot sent a "Dot self-report" since the last session (its 5-day review), copy it in as one row: suggestions made/accepted, resumes done/missed/failed, relays, mistakes. Check the revert rules at the top of the file. On a completed review add its date as `--dot-review YYYY-MM-DD` to harvest. Supply the fourth-review inventory, usage decisions and incomplete coverage from its output. List triggered revert rules under WAITING FOR YOU.
   - `docs/USAGE.md`: one row per PR in the file's cell formats. Record the PR number in each row. If the PR does not exist yet, add its number on the same PR branch as soon as it exists. Run `uv run python scripts/usage.py codex` first. Ask the user once for "My minutes" (a rough number: approvals, copies, checks), how often they asked "what's next", and the usage of every paid model and service on the list at the end of `docs/USAGE.md`, never just one (when Claude runs on paid credits, there is no %: write its total tokens `T <total>`, summed from the session transcript's usage fields, then the euros the user reports, and add an estimate-vs-real row to the `process.md` "Credit estimates" table, estimating with the last row's real rate); add this session's starting token overhead (from `/start-session`) to the sessions table. Fill the Codex tokens (`T 0.43M` in the Codex cell), `Gate failures` and `Vibe findings` too; they feed the mode comparison (PLAN point 37). On a `MODE COMPARISON` line from `harvest_check`, propose which mode fits which kind of task.
   - `seeds.md` replay candidates: one line per PR of this session (task, spec path, base commit; PLAN point 38), saving the spec to the run folder first.
   - `runs/gate/warnings.txt` (written by the last gate run): if it is not empty, list each `WARN newline: <file>:<line>` line under WAITING FOR YOU (a `write_text` or `open(..., "w")` without `newline=` in a locked file; fixed later through `checks/proposed/` and `git mv -f` with the user's OK). Add `mode` (`budget` or `normal`) to each PR's USAGE row.
   - The run summary's `## Usage` block lists planned vs actual model and effort per task (AGENTS rule 25); log each mismatch in `docs/learning/routing.md`.
   - After the lesson check in step 6, run `uv run python scripts/harvest_check.py --lesson-report <run-report-path>` (zero tokens; it appends new alarms to `docs/learning/alarms.md`, which Dot reads). Record the first full gate outcome in the trailing USAGE column and first-attempt evidence, practice and measured usage in the run summary using that file’s formats. Record approved retirements with `scripts/learning_review.py` and preserve the original text. Put each line it prints (ALARM, REVIEW, BACK TO DOT, ERROR, SKIPPED for USAGE cells not in the agreed format) under WAITING FOR YOU; each alarm shows only once. When the user or Dot calls an alarm false, log it in the `dot.md` "False alarms" table. Dropping or loosening an alarm, or pausing a check in Dot's review, needs the user's yes and a HARNESS CHANGES line; a paused check first gets a watch alarm in `harvest_check.py` and a row in the `dot.md` "Paused checks" table.
5. **Update your memory** with the same as STATUS, in the project's progress memory file. Update the file; don't add a duplicate.
6. **Check lessons, then commit and push.**
   - Run `uv run python scripts/lesson_evidence.py --base <session-start-sha> --cohort` with earlier implementing commits cited by new or revised lessons supplied through `--prior`. Save stdout as the lesson JSON for `harvest_check.py --lesson-report <run-report-path>` and surface stderr alarms and failed IDs under WAITING FOR YOU. The checker verifies every applied anchor and fails on stale evidence or an expired deferral. Renew or apply the lesson before closeout can continue. Retain pending alarm IDs in the run summary if the learning log is full. A passing check is required before any closeout commit, push or PR.
   - Commit on the current feature branch, based on `refs/remotes/github/master`. Write the message to a file and use `git commit -F <file>`.
   - If the session is on a feature branch with an open PR, commit the end-session changes on that branch and push them to the same PR before it is merged. Only push the feature branch. Stop if refs/heads/master exists. Use a substantive PR body file and follow AGENTS rule 27 for commits, descriptions and comments.
   - Ask the user before pushing, unless they already said to push in this session.
   - Review (PLAN 52): if every changed path is a status or log file (`docs/STATUS.md`, `docs/USAGE.md`, `DECISIONS.md`, `docs/LESSONS.md`, `docs/learning/`), the raw gate is enough; log the exempt PR and its paths in `docs/learning/process.md`. Any other path (`AGENTS.md`, `docs/PLAN.md`, `.claude/commands/`, code) gets the Vibe review before the push.
   - Merged branches (standing OK from the user, 6 Dec 2026, no need to ask): once the PR is merged and the host base refresh succeeds, delete every local branch that `git branch --merged refs/remotes/github/master` lists, with `git branch -d` only (never `-D`, never remote branches, never a worktree's checked-out branch); an unmerged branch is only listed under WAITING FOR YOU. Name the deleted branches in the summary.
7. **Save the dashboard closeout.** In trusted main, write `runs/session/close-input.json` with lists of short text for `done`, `findings`, `lessons` and `harness_changes`, the `next_session` name, and the owner's `owner_minutes` and `next_asks` counts. Run `uv run --no-env-file python scripts/session_tasks.py close --file runs/session/close-input.json`.
8. **Reply with this summary only, a few words per line.** Add the HARNESS CHANGES section only if the harness changed this session (a new or changed rule, hook, script, expertise file, skill, promotion from Dot's review, model or effort change, or a revert); one line each, names only, and log the same lines in `docs/learning/process.md`:

```
THIS SESSION
- <done item>
FIXED (mismatches found)
- <item> (or "none")
HARNESS CHANGES
- <name>: <before> → <after>; <how it helps>; <how it's measured>
NEXT STEPS
1. <name>: <one-line what happens next>
WAITING FOR YOU
- <approval or question> (or "nothing")
```
