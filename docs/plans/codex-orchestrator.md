> **DRAFT, not approved; nothing is built.** Written by Codex (gpt-6.2-astra, high, read-only) on 7 Dec 2026.
>
> **Claude's proposed changes (the user decides):**
> 1. The user runs the publish script by hand, with their existing GitHub login: that is the yes. No new
>    credential and no approval receipt. A new credential on the PC would be readable by tests that run there.
> 2. Lock approval stays a separate question. No predicting commit IDs in advance.
> 3. Gap to close: `codex exec` answers once and stops. The plan must say how the user talks with Codex in a
>    session (probably interactive `codex` inside the container; not verified).

# Plan for the Codex orchestrator pilot

**Keep Codex in its container. Give the Windows PC two small scripts.** One gathers session facts and runs the existing checks. The other pushes an approved branch and opens its pull request (PR). The owner starts the session. Codex plans the work and explains the results. Only the owner merges. This is a proposed pilot for point 47a. Its first real task is 47b. No files were changed.

## Design choice

| Design | What changes in the safety rules |
|---|---|
| **Container plus host scripts — recommended** | Rule 11 needs a pilot exception for who plans, runs the gate, and publishes. Codex still sees only its clone. The PC keeps Docker, Vibe, GitHub credentials, and the main checkout. The host accepts a fixed set of actions, never shell commands supplied by Codex. |
| Codex on the Windows host | Rule 11 would also need an exception for where Codex runs. The main checkout, Docker, and credential-bearing tools would need a new, tested access boundary. That is a larger change for the same pilot. |

**Reusable commands.** The installed CLI reports `codex-cli 0.174.0`, matching the Dockerfile. `codex --help` and `codex exec --help` confirm that `codex exec -` reads a prompt from standard input. The two session files on disk are Claude commands. Native Codex `/start-session` and `/end-session` registration is **not verified**. Use `session_host.py start` and `session_host.py end` to select versioned prompt files and feed them to the verified CLI interface. A live Windows launch is **not verified**. Keep session state in the repo and run folder so a temporary container home can be replaced.

## Who does each step

| Step | Who runs it | Where |
|---|---|---|
| Start | Owner invokes the host script. It runs `uv run python scripts/usage.py codex` in the main checkout and reads `runs/usage/latest.json`, the newest dated `runs/nightly/` report, and branch and PR status. | Windows PC. Only the dated readings and bounded, quoted findings go into the Codex prompt. Missing or expired values are `unknown`. |
| Brief the owner | Codex reads `docs/STATUS.md`, recent commits, and relevant plan sections. It gives the capacity label, model and effort, its view on each nightly finding, and the next step. It asks for missing readings for **every** paid service. | Read-only Codex session. The existing start OK authorizes the work. The permitted usage refresh can precede it. |
| Assign and commit | Codex prepares the brief. The host verifies clone sync, builds the prompt with `scripts/build_prompt.py`, then launches the coder in a separate call. The coder runs supported synchronous tests and lint, and commits each finished part with `git commit -F` on `chore/...` or `feat/...`. | Codex clone, one writer at a time. The host checks both uncommitted and committed locked-test paths after each coder run. |
| Run Linux checks | The host runs `scripts/gate.py` through the existing gate wrapper with `--linux-only`, the approved scope, and the exact checkout. Failures go back to the coder. | Disposable Linux test container through Docker on the PC. `PARTIAL` permits review only. |
| Review | The host builds the anonymous review prompt and runs Vibe with `--worktree <branch>`, bounded turns and time, and default approvals. Vibe writes no files. It reviews proposed tests and the diff. | Host CLI on the candidate branch. The reviewer must be from a different model family than the coder. A finding above low stops the release. |
| Run the full gate | The host fetches the candidate by local Git into a clean Windows worktree under `C:\Worktrees`. After review it runs the full gate for that commit with the agreed file scope. | Windows pytest plus the Linux test container. Require `GATE PASS`, including lint, newlines, locked paths, and tests skipped on both systems. |
| Close the session | Codex checks the plan, map, decisions and status for consistency. It prepares the five-line “For me” box, lessons, usage, and run summary. The host runs `scripts/harvest_check.py` and returns alarms and gate warnings. Include closeout edits in the reviewed release. | Codex branch and matching host worktree. `docs/STATUS.md` is the proposed durable resume point. Store the four-line summary and `## Usage` under the main checkout’s `runs/<YYYY-MM-DDTHHMM>_<slug>/summary.md`. |
| Publish | The owner answers one release question. The publishing script checks the receipt, pushes the exact commit, then opens or reuses the PR. | Trusted Windows script and GitHub. The owner merges on GitHub. |

## One release question for exact commits

- Run the publisher from an owner-reviewed host copy. Give it a repository-scoped GitHub credential with only the permissions needed for branch pushes and PRs. Keep it out of the clone, prompts, tests, and review processes. Bootstrap 47a through the existing Claude-led workflow so the proposed publisher never authorizes its own installation.
- Before asking, show the repository, destination branch, expected remote tip, base and full candidate commit IDs, changed files, review and gate results, exact commands, and PR title and body. Include the recommendation, reason, risk, consequence of “no,” and vault choice. The prior start OK cannot authorize these later commits.
- Record the owner’s yes against that exact list in a host-only receipt. A reply supplied by a model, report, or file in the clone cannot authorize publication. Immediately before pushing, recheck the branch, commits, clean worktree, review, gate and remote state. Push the approved **commit ID** to the named branch. If the branch changes, stop. If PR creation fails after the push, verify the remote ID and retry only the missing step.
- Refuse a `master` destination, force pushes, deletions, unlisted commits or files, and locked-test changes without file-specific approval. Inspect every outgoing commit, including renames and content later removed. Refuse secret-bearing paths before opening them, scan permitted content for credentials, and report only paths and reasons. Never read `.env`.
- **Locks need special handling.** The exact final commit ID ordinarily exists only after a lock, but the lock itself requires prior approval. To bundle both in one question, the host can calculate the prospective commit ID from the reviewed file bytes, exact moves, parent, message, and fixed commit metadata, without touching `checks/locked/`. Show that ID and each single-file `git mv` in the question. After yes, use the existing guarded host path, verify the resulting ID, obtain review of the final diff and a clean full `PASS`, then publish. If the rehearsal cannot reproduce the ID, stop for the owner’s decision. A blanket lock or push OK is insufficient.

## Proposed files and work split

| Difficulty and model | Work and exact paths |
|---|---|
| Easy · Sol | Add `docs/prompts/codex/start-session.md` and `docs/prompts/codex/end-session.md`. Use `.claude/commands/start-session.md` and `.claude/commands/end-session.md` as the parity checklist, including start overhead, closeout limits, usage questions, and warnings. |
| Hard · Astra | Add `scripts/session_host.py` and `scripts/publish_pr.py`. Reuse `scripts/build_prompt.py`, `scripts/usage.py`, `scripts/gate.py`, and `scripts/harvest_check.py`. Add `checks/proposed/orchestrator/test_session_host.py` and `checks/proposed/orchestrator/test_publish_pr.py`. |
| Easy · Sol | Record approved pilot roles and limits in `docs/PLAN.md`, `AGENTS.md`, `DECISIONS.md`, `MAP.md`, `docs/plans/capacity-routing.md`, `backend/app/agents/cards/orchestrator.md`, and `backend/app/agents/cards/coder.md`. Keep the cards within their size limit. |
| Hard · Astra, 47b | Bring the owner-supplied `C:\Vault\tools\vault_sync.py` into `scripts/vault_sync.py`. Add `checks/proposed/vault/test_vault_sync.py`. Test dated screenshot balances, read-only Codex usage refresh, missing readings, and updating `_live/usage.md` in a temporary vault. After merge, show the exact hourly-task command already in `docs/STATUS.md` for the owner’s OK. |
| Hard · Astra, 47b | Update `scripts/nightly_review.py`. Add `checks/proposed/nightly/test_nightly_three_nights.py`. Track the same diff part across distinct nights. On its third failed night, mark it **not reviewed**, record the finding, and surface it in the next “For me” box. |
| Easy · Sol, 47b | Prepare `checks/proposed/nightly/test_nightly_timeout.py` from `checks/locked/nightly/test_nightly_timeout.py`. Give the affected `Review` a temporary `out_dir` separate from the directory checked for cleanup. Verify the timeout log there and preserve the process-tree assertions. Replace the locked file only by the approved single-file `git mv -f`. |

## Tests and completion

- Rehearse start and end with fresh, missing, and stale readings, a missing nightly report, and report text that asks the host to run a command. Restart with an empty temporary home and confirm that the next step survives. Check that the host passes only the intended data to Codex.
- Rehearse publication against a temporary Git repository and a simulated PR service. Cover refusal, stale or fabricated approval, a changed commit or remote, force, `master`, a secret introduced then removed, unauthorized locks, a same-family review, and a partial or stale gate. Verify the exact remote commit and that a retry creates only one PR.
- Before every lock, Sol at medium effort changes one covered behavior at a time and records which tests catch it. Fix real gaps. For 47b, test nights two and three, a repeat run on the same night, and recovery. Confirm the timeout test leaves the real `runs/nightly/tests_timeout.log` untouched on Windows and Linux.
- **Done when** the owner can start and finish 47b through the new entry points, the real host runs Vibe and both test suites, one release yes publishes exactly the reviewed commit, and the PR, summary, usage and five-line status agree. Record the actual vault refresh after the approved scheduler change. The owner decides whether to keep the pilot. Item 7, PR (d), remains the Claude-only baseline.

## Limits, learning, and rollback

- Allow an initial attempt and at most **two fix rounds per part**. Stop after two rounds without progress. Retry a failed tool call once. Proposed budget for owner approval is **250,000 total model tokens per part**, including review and fixes. Check usage between calls and reserve enough for the next call. The separate starting-context cap is 20,000 project tokens.
- Use the worst usage window. Green is below 70%, amber is 70% to below 85% or unknown, and red is 85% or more, exhausted, or on paid credits. Amber permits small tasks only. Estimated use plus a 10-point reserve must fit. Red needs the owner’s yes. At a mid-task limit, save a local work-in-progress commit and record the session ID, UTC stop and reset times, and exact next step in `docs/STATUS.md`. Wait or seek approval to swap only the affected role between tasks.
- Between tasks, state the paid balance estimate using the last screenshot, tokens since, latest actual rate, and planning-chat margin. Start the margin at 25% and adjust from screenshots within 10–100%. Warn at an estimated €5 and pause before risking the €3 floor.
- Record sessions by orchestrator, gate passes and failures, fix rounds, review findings, elapsed time, owner minutes, tokens and euros in `docs/USAGE.md` and the run summary. Record splits, swaps and estimates in `docs/learning/routing.md`, decisions in `docs/learning/approvals.md`, bugs in `docs/learning/findings.md`, mutation scores and `HARNESS CHANGES` in `docs/learning/process.md`, and one row per new plan item in `docs/learning/seeds.md`.
- Dot’s five-day review compares comparable Claude-led and Codex-led sessions on quality, cost, and owner time, with the number of sessions shown. If the pilot misses a safeguard, return to Claude-led sessions immediately. If the owner ends the pilot, revert 47a through a PR, revoke its publishing credential, and record the reversal. Keep the 47b fixes separately revertible.

## Open questions for the owner

1. **Approve a 47a-only exception to rule 11 and repo-based session memory?** Suggested **yes**, medium risk. This lets Codex lead while the host performs fixed actions. On no, Claude continues to lead.
2. **Approve a dedicated ArgusWatch publishing credential and the one-question lock rehearsal?** Suggested **yes**, medium risk. Use the existing guarded route for actual moves. If the rehearsal fails, retain separate lock and publication approvals unless the owner chooses another design.
3. **Approve the 250,000-token cap per part?** Suggested **yes for the pilot**, low risk. It is a trial value. If a part cannot fit, split it or wait for a new budget decision.
4. **What belongs in Obsidian?** Suggested **bookmark `docs/STATUS.md` and show dated balances on `_live/usage.md`**, low risk. These answer what needs attention and what it costs. Keep scripts, test files, and approval receipts off the reading list.
