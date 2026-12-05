# STATUS

Updated 2026-12-05 (end of the Task 0 session).

## Done
- Weeks 1 and the nightly, pilot 1, fences, approvals, relayed OKs: PRs #3–#13 merged. Week 2 plan: PR #15. PR (a) login + run folders: PR #16. End of session 5 Dec (morning): PR #17.
- PR #18 open (feat/task0-codex-setup), Task 0: Codex 0.174.0 in its own `codex` container (Docker's default seccomp + six namespace calls; mounts only `C:\Worktrees\ArgusWatch-codex` and the codex folder of cli-auth); root-owned requirements (read-only/workspace-write only, file login, no MCP, no web search, `.env` and `auth.json` unreadable); OpenAI terms row (build only, rule 15 unchanged); hook patch (Codex bypass flags, "Vibe" mentions, Vibe findings 1–3); 3 test files locked (`checks/locked/codex/`, `hooks/test_guard_cli_calls.py`); 439 tests; one hostile Codex run stayed inside the fence. The user is logged in to Codex in the container.
- Clone `C:\Worktrees\ArgusWatch-codex` on `master` (7a66db9), no remote. Merged `chore/*` branches deleted.

## Where things are
- 5 Dec, 17:05 UTC: PR #18 merged. Branch `feat/mcp-server` (PR (c), item 6, pilot 2), local only, not pushed. Run folder `runs/2026-12-05T1531_mcp-server/` (spec, test reports, gap review; gitignored).
- Done on the branch: codex image safe.directory, fastmcp 4.2.7 + joserfc; narrowed locked-folder deny rules (the mkdir works); 3 locked-test fixes; item 6 answers, Codex and Claude model rules, the Windows + Linux gate (PLAN v2 points 19-20, "Testing and evals", DECISIONS); item 6 tests locked in `checks/locked/mcp/` (ca63dd5).
- Gate now: Windows 439 passed, Linux 425 passed + 14 Windows-only skips; `checks/locked/mcp` fails at import until the server exists.
- c1 ran 17:49-17:56 UTC (Codex `gpt-6.2-astra` high), committed as WIP (2dc9f03). Codex couldn't test it: its `workspace-write` sandbox (network off) refuses every socket call, even a local `socketpair` (probe 5 Dec), so the async tests stall inside it.
- c1 gate outside the sandbox (18:05 UTC): Linux 99 passed, 17 failed (4 are the c2 role lists), 1 skipped; Windows 84 passed, 18 failed, 15 skipped. Output in the run folder (`gate_c1_*.txt`).
- Decided (user, 18:20 UTC): test feedback from the throwaway test container (`scripts/linux_tests.sh`, PLAN v2 point 22); Windows run only after Vibe's diff review; at most 2 Codex fix rounds per part, then Claude fixes; fix rounds on astra medium. Codex after c1: 5-hour 56% used, weekly 25%.
- c1 done after fix round 1 (astra medium, 1dabe4f) + coder card trim (77bf346): Linux container 537 passed, only c2/c3 MCP cases fail (4 c2 role lists, `test_interleaved_http_identities` needs `save_note`, test_fetch, test_git, test_run_tools); Windows without `checks/locked/mcp` 439 passed. Note: two earlier Windows runs (18:01, 18:15 UTC) imported c1 code before Vibe's review; from now on Windows runs before Vibe use `--ignore=checks/locked/mcp`.
- Host-safety check of the code that ran on Windows before review (user's request): clean (my scan + a focused Vibe pass).
- Vibe c1 diff review done (18:17 UTC): 3 medium (continuation memory cap, limit measured before the JSON-RPC wrapper, resources not size-checked), 4 low. User decided: caps 1 MiB per stored result, 8 MiB per run, oldest dropped first, over-cap "Result too large."; #2 and #3 accepted as low (#2: the locked contract counts the CallToolResult); #5 raw CRLF kept, with `test_read_more_is_capped`'s fixture now `write_bytes` (locked 795b8fc).
- c1 fix round 2 done (da5a366, Codex astra medium 426k in / 3k out + Claude's raw-text change): #1, #7 fixed; #4 left (locked `test_ended_run` expects an empty tools/list). Linux container: c1 files 112 passed (incl. a "Result too large." probe), whole suite 537 passed, only c2/c3 fail. Vibe re-check: one low, no change.
- Windows MCP run (after Vibe): 537 passed, only c2/c3 fail. Gaps found: the Kelvin-sign spelling test skipped on BOTH systems, and ruff I001 in 6 locked MCP files (backend is first-party now). Fixes locked with the user's OK (6 single-file `git mv -f`); `ruff check .` clean again. Sync the clone after c2 ends (Codex is working in it).
- **LIMIT STOP (Codex), 18:42 UTC.** c2 (astra high, started 18:37) hit the Codex Plus usage limit (5-hour window). Reset: **22:49 UTC** (Codex said "10:49 PM", container clock UTC). Partial c2 work saved unreviewed on the clone's branch `wip/c2-codex` (28332d6: git_tools.py, fetch.py, server.py, docs); `feat/mcp-server` (clone and here) is clean c1 + locks. User (18:50 UTC): wait for the reset; Dot resumes c2 at 22:54 UTC on astra high (full window then); fix rounds stay on astra medium. Usage note for the run summary: Codex usage before c2 was not measured; c2 hit the limit ~5 minutes in.
- **c2 RESUMED 22:55 UTC by Claude Code** on the user's order (Dot had not started by 22:54:55; not a Dot miss: Dot couldn't identify the session by design. Fixed for next time: PLAN v2 point 21, a limit stop's STATUS names the session ID and "idle since <UTC>"). Clone on `wip/c2-codex`; output `/tmp/c2_run.jsonl`, `/tmp/c2_report.md` in the codex container. Next: the gate below.
- Resume (Dot: 5 min after 22:49 UTC, i.e. 22:54 UTC): in the clone `git -C C:/Worktrees/ArgusWatch-codex switch wip/c2-codex`, then `docker compose exec -T codex sh -c 'timeout 3000 codex exec --json -m gpt-6.2-astra -c model_reasoning_effort="high" --sandbox workspace-write -o /tmp/c2_report.md - > /tmp/c2_run.jsonl 2>/tmp/c2_run.err; echo exit=$?' < runs/2026-12-05T1531_mcp-server/codex_c2_resume_prompt.md`. Then: c2 gate in the test container (`scripts/linux_tests.sh`; template `runs/2026-12-05T1531_mcp-server/gate_template.sh`), at most 2 fix rounds (astra medium), Vibe diff review, Windows run (never before Vibe), commit to `feat/mcp-server`; then (git, fetch_url; astra high first pass, at most 2 fix rounds on astra medium), c3 (run tools; sol medium), mutation check, USAGE.md change, run summary, push + PR with the user's OK.
- Resume (if a limit stopped the build): rerun the Vibe c1 review if it has no output; fix findings above low; then the Windows MCP run; then c2 (git, fetch_url; astra high first pass, then at most 2 fix rounds on astra medium), c3 (run tools; sol medium), USAGE.md change, run summary, push + PR with the user's OK.

## Next step
1. PR (c) MCP server, pilot 2: update the clone to master (`git -C C:/Worktrees/ArgusWatch-codex fetch C:/Projects/ArgusWatch master`), build its `.venv` before each Codex run (no network in the sandbox), set git `safe.directory` for `/worktrees/codex` in the codex image; Codex writes the item 6 spec (read-only), then codes item 6 (workspace-write); Vibe reviews spec and diff; Claude runs the check gate.
2. PR (d) limits + `api` service, `PgRunStore`, integration test in the container (item 7 = Claude-only baseline).

## Open questions
- Hook gap (low, Vibe re-check): a quoted or wrapped shell after a pipe (`| "sh"`, `| env sh`) keeps the mention-only exemption. Patch + Copy-Item later.
- Locked-folder `mkdir` is refused by Claude Code's permission check (the user makes the folder by hand); an allow rule needs a settings change (fenced).
- Week 3: a queue consumer in the codex container for coding runs; agy login method; a new folder under `C:\Projects` needs its own env-mask line.
- Format: 4 old unformatted files (`scripts/nightly_review.py`; `checks/locked/nightly/test_nightly_review.py` via proposed + `git mv -f`; `.claude/hooks/guard_paths.py`, `.claude/helpers/github_mcp_headers.py` fenced).
- Nightly: cap model findings at medium; the 2026-12-04 report's findings 1–3 are accepted history (3 Dec, before the git mv rule), 4–13 model noise.
- Windows "open this .py with?" dialog (5 Dec): still to check the hook's `python` call, the Vibe runs, the hidden launcher.
- PR #16 known limits: login lockout per path, run-folder writes from one process, `wipe` without the passkey lock, no directory fsync.

## Waiting for the user
- Merge PR #18 on GitHub.
- Check `runs/nightly/last_run.log` after the 6 Dec 02:00 hidden run.
