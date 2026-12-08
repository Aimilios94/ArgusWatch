# Findings log

Real bugs and false positives found while building ArgusWatch, one row each.
Written by Claude Code (`/end-session` adds at most 3 rows per session).
Cap: 150 lines.

| # | Date | Bug | Type | Caught by | Fix |
|---|------|-----|------|-----------|-----|
| 1 | 2026-12-05 | Locked-folder `mkdir` allow rule can't override a deny rule | config/permissions | Claude (Haiku probe) | Narrowed deny patterns `checks/locked/*/*` + `**/*.*` |
| 2 | 2026-12-05 | Forged-cookie test broke after fastmcp pulled in httpx2 (Starlette TestClient prefers it) | dependency side effect | Claude, check gate | Test sends raw cookie headers (locked) |
| 3 | 2026-12-05 | Spec review: "fastmcp has no `meta=` / `send_discover`" was wrong | false positive (library API) | Claude, checked installed signatures | Finding rejected |
| 4 | 2026-12-05 | Codex `workspace-write` sandbox refuses every socket, async tests stall | environment | Claude probe | Throwaway test container `scripts/linux_tests.sh` |
| 5 | 2026-12-05 | Coder card over the locked 2,000-char limit after a rules edit | size limit | Locked test `test_repo_context` | Card trimmed to 1,965 |
| 6 | 2026-12-05 | Two Windows runs imported unreviewed Codex code on the host | process/safety | Claude (self-report) | Windows only after Vibe; host-safety check clean |
| 7 | 2026-12-05 | fastmcp reads `.env` from the working folder by default (`FASTMCP_ENV_FILE`) | secret exposure via library default | Claude host-safety scan | Already guarded: `FASTMCP_ENV_FILE=os.devnull` |
| 8 | 2026-12-05 | No byte cap on stored `read_more` continuations (~20 GiB per run) | resource exhaustion | Vibe diff review (medium) | 1 MiB per result, 8 MiB per run, "Result too large." |
| 9 | 2026-12-05 | Result limit counted before the JSON-RPC wrapper | spec mismatch | Vibe (medium) | Accepted low: locked contract counts the CallToolResult; documented |
| 10 | 2026-12-05 | CRLF to LF conversion changed files on read then write; a locked test relied on Windows newline translation | platform behaviour / fixture | Vibe (low) + Claude | Raw text kept; fixture uses `write_bytes` |
| 11 | 2026-12-05 | Proposed ended-run request guard would break locked `test_ended_run` | fix conflicts with contract | Codex (fix round 2) | Left as is |
| 12 | 2026-12-05 | Kelvin-sign spelling test skipped on both Windows and Linux, never ran | test never runs (skip parity) | Claude, Windows gate | Test makes the folder real; mutation check proves it |
| 13 | 2026-12-05 | Ruff I001 in 6 locked tests once `backend.app.mcp` existed | lint drift | Claude, lint gate | Import order fixed (locked) |
| 14 | 2026-12-05 | Kelvin test's folder flagged as persistent litter | false positive (missed `tmp_path` fixture) | Claude | Finding rejected |
| 15 | 2026-12-05 | Gaps in spec and tests written on sol (default effort) | test gaps | Codex astra high gap pass | Fix rounds on the tests before locking |
| 16 | 2026-12-05 | `test_git.py` fixtures wrote CRLF on Windows: (a) the alternates path got a trailing CR, git couldn't find the folder; (b) `make_repo` files changed only under host `autocrlf`, which the git tools ignore by design | test fixture CRLF on Windows | Claude, Windows gate; Vibe widened it (the other 24 writes) | `newline="\n"` on all 27 writes in the file (locked) |
| 17 | 2026-12-06 | Caps added in fix rounds (continuation 1 MiB / 8 MiB per run; commit 8,000 chars / 100 paths; git copy budget 256 MiB) had only probe scripts: breaking them survived every locked test | fix-round limit without a locked test | Claude, mutation check | `checks/proposed/mcp/test_caps.py` (13 cases; each mutation now fails 2); rule: such a limit gets a locked test in the same round |
| 18 | 2026-12-05 | Locked test helper `call(self, client, name, **arguments)` collided with a tool argument also called `name` (7 false failures) | helper kwargs collision | Claude, check gate | `call` takes its own parameters positional-only (`/`) (locked) |
| 19 | 2026-12-06 | harvest_check accepted `S a→b` / `5h a→b` without the weekly part while the documented format required it | spec mismatch | Vibe diff review (medium) | User chose A: W optional (no alarm reads it), documented; tests pin "S only counts, W only is skipped" |
| 20 | 2026-12-06 | Review: Stop hook on bare `python` (3.14) not uv's 3.12; paused-check ERROR repeats each session; BACK TO DOT only on newly logged alarms | false positive ×3 (by design: stdlib-only hook like the guard hook; a config error should nag; old conditions must not re-trigger) | Vibe diff review (1 medium, 2 low); re-check low "no Codex 5h-only test" (false: `W ?→44` is not a W part) | Rejected (user, 6 Dec) |
| 21 | 2026-12-06 | A Codex run was launched in the same command batch as its brief edit; the edit was blocked by the guard hook, so the old brief and an unsynced clone were sent (about 1 minute of astra tokens, no files changed) | process (batch of dependent steps) | Claude, noticed the blocked edit in the tool result | Run stopped; brief rebuilt; rule: launch Codex only in its own call after the brief, prompt and clone sync succeeded |
| 22 | 2026-12-06 | PARKED: nightly findings capped at medium. Only the model (qwen) findings are capped; fixed-check findings (locked additions, replacements, raw edits) stay `high`, so likely only the model-findings test (`test_nightly_review.py:214`) changes | parked change | Codex (stopped on locked tests) | DONE 6 Dec: capped; `test_nightly_review.py` changed and locked |
| 23 | 2026-12-06 | UNEXPLAINED: Windows "How do you want to open this .py file?" dialog on 5 Dec ~11:37 (mutate.py and a manual nightly rerun were running). Codex found no direct `.py` launch in scripts, backend, docker, docs or the launchers | unexplained | user; Codex search found nothing | If it appears again the user screenshots it with the time |
| 24 | 2026-12-06 | PARKED: `ruff format` lists 3 protected files (`.claude/helpers/github_mcp_headers.py`, `.claude/hooks/guard_paths.py`, `checks/locked/nightly/test_nightly_review.py`) | parked change | Codex (sub-task 6) | `test_nightly_review.py` formatted 6 Dec; the 2 `.claude/` files are left |
| 25 | 2026-12-06 | KNOWN, not fixed (low): the nightly tree kill falls back to killing only the direct child if `taskkill` itself fails (the drain is time-limited, so no hang) | known limit | diff review of #23 | Not fixed |
| 26 | 2026-12-06 | KNOWN, not fixed (low): `taskkill /T` snapshots the tree once; a child spawned later survives (bounded by the drain timeout) | known limit | diff review of #23 | Not fixed |
| 27 | 2026-12-06 | KNOWN, not fixed (low): `nightly_review.cmd` exit code can be masked (124 becomes 1) if the temp-folder delete throws after `taskkill` | known limit | diff review of #23 | Not fixed |
| 28 | 2026-12-06 | The brief for the cleanup said "ignore session rows before 6 Dec", which contradicts the locked `test_start_tokens`; Codex stopped after 36k tokens, no file changed | spec error (contradicts a locked test) | Codex (stopped as the brief told it) | Locked test changed for the 20,000 cap (Vibe: no findings, `git mv -f` with the user's OK); date filter dropped, alarms already fire once per subject |
| 29 | 2026-12-06 | The new newline check missed `open(..., "a"/"x"/"w+")`, `Path.open("w")` and a positional `newline`; after widening it flagged `tarfile.open(mode="w")` (binary) | gap + false positive | Vibe (gaps), gate (tarfile hit) | 2 Codex fix rounds; exempt binary receivers and `fileobj=` |
| 30 | 2026-12-06 | The mutation check found 7 real gaps in 3 new test files that passed the gate and the diff review (gzip exemption, stale warnings file, empty Mode, double timeout, poll, pipe close, Windows-only branch); score 24/33 → 31/33 | weak test | Codex (sol, mutation check) | 19 test cases added; 2 accepted survivors (Mode unused, `KILL_TIMEOUT_S`) |
| 31 | 2026-12-06 | `harvest_check` skipped the format check on every run row with a mode, so a bad usage cell would silently disable its alarm; passed 12 new tests and a 17/17 mutation check (neither covered the removed branch) | fail-open from an ambiguous brief | Vibe diff review (medium) | 2 lines removed, exact SKIPPED test added |
| 32 | 2026-12-06 | Mode table written with LF into a CRLF `routing.md` (mixed endings); a new test sliced `alarms.md` by the header's length | platform behaviour / brittle test | Vibe diff review (2 low) | Fixed before the lock: the block takes the file's endings; the test filters the row |
| 33 | 2026-12-06 | A 3-column replay table in `seeds.md` broke the locked six-cell rule | doc shape | locked test (Windows run) | Replay candidates written as a list |
| 34 | 2026-12-06 | Review said new plan points had no `seeds.md` row; the rows existed but the diff sent to it left `seeds.md` out | false positive (partial diff) | Vibe docs review (medium) | None; send every changed file when a rule needs it |
| 35 | 2026-12-07 | KNOWN, not fixed (low): `usage.py` status line prints a tiny float percentage in scientific notation | known limit | Vibe diff review (usage script) | Not fixed |
| 36 | 2026-12-07 | KNOWN, not fixed (low): `usage.py` reads stdin and the old `latest.json` with no size cap | known limit | Vibe diff review (usage script) | Not fixed |
| 37 | 2026-12-07 | KNOWN, not fixed (low): a failed write in `usage.py statusline` shows the old values with no note (exit 0 by design) | known limit | Vibe diff review (usage script) | Not fixed |
| 38 | 2026-12-07 | KNOWN (low): the mutation row in `process.md` says "PR A" instead of the PR number | doc placeholder | Vibe diff review (usage script) | Filled in (PR #29) |
| 39 | 2026-12-07 | The nightly re-reviewed the same first diff parts every night (25 of 193) and its bookmark stayed at 3 Dec, so old findings repeated | design gap | Claude (session start) | Progress saved per diff part (`parts.json`) |
| 40 | 2026-12-07 | Nightly tests time out after 10 min at 02:00; by hand 178 to 200 s, also with the task's TMPDIR, priority and open stdin; no sleep events | open, cause unknown | nightly report | A timeout now records the last test and stack dumps (`tests_timeout.log`) |
| 41 | 2026-12-07 | KNOWN, not fixed (low): the 2-hour wrapper in `nightly_review.cmd` could not delete its temp folder (`_rust.pyd` access denied), leaving `argus-nightly-*` in %TEMP% | known limit | `last_run.log` | Not fixed |
| 42 | 2026-12-07 | Review: "the bare `raise` drops the drained output"; the `raise` is inside the inner handler and re-raises the updated exception | false positive | Vibe diff review (high) | None; the test for that case passes on both systems |
| 43 | 2026-12-07 | KNOWN (low): the nightly parts tests compute part ids with the code's own formula; the timeout-log test pins an exact byte count; the last-test pattern is loose | known limit | Vibe diff review | Not fixed |
| 44 | 2026-12-07 | Claude listed open PRs with `gh` although the session rule said GitHub MCP only (no GitHub MCP in the session) | rule slip | Claude, own report | User, 7 Dec: `gh` is fine for read-only PR listing |
| 45 | 2026-12-07 | Launcher: a linked clone root passed the check; no re-check before launch; a filled `.env` in the clone was not refused | safety gap | Vibe diff review | Fixed in fix round 2 |
| 46 | 2026-12-07 | Review: "the expertise-file link check can never fire"; it compares the resolved path with the given one and does fire | false positive | Vibe diff review (medium) | None |
| 47 | 2026-12-07 | Review: the clone check can refuse a safe folder on Linux/macOS when a parent is a link; the launcher runs only on the Windows host | known limit | Vibe re-check (medium) | Not fixed |
| 48 | 2026-12-07 | KNOWN (low): `ruff format --check .` fails on 2 older protected files (`.claude/helpers/github_mcp_headers.py`, `.claude/hooks/guard_paths.py`) | known limit | Claude, Windows checks | Not fixed (protected files) |
| 49 | 2026-12-08 | Pilot commit handoff: Codex leads and prepares the diff and message, but its clone's `.git` is read-only in the container and escalation is unavailable. The host checks need a committed candidate | pilot workflow gap | First Codex-led leftovers session | Owner stages the listed files and commits in the host-side clone for this candidate. Permanent commit ownership is open |
| 50 | 2026-12-08 | The Linux gate for `c5c84ac` failed from PowerShell because `sh` was missing from PATH. The clone report showed only `GATE FAIL` and the commit SHA | pilot gate and diagnostics gap | Owner rerun | Adding Git's `usr\bin` to PATH restored the gate (1046 passed, 16 skipped). Make `session_host.py` find `sh` on its own or explain how to fix PATH. Include a bounded error tail in failed gate reports |
| 51 | 2026-12-08 | Two Vibe reviews of `c5c84ac` timed out after about 15 minutes. Vibe reported zero tokens and empty stdout. The host captures stderr but discards it from its review artifacts | pilot review and diagnostics gap | Owner reruns after the power cut | Preserve a bounded, redacted Vibe error tail and fail early on a definitive startup or authentication error. The underlying timeout cause still needs a host probe |
| 52 | 2026-12-08 | Windows Vibe 3.2.0 starts interactively in Accept Edits. The host review passes a worktree and a read-only prompt but sets no approval policy. The project config fences specific paths and sets no policy | pilot review permissions gap | Owner login probe and launcher inspection | Verify and select an explicit non-editing review configuration before resuming reviews. The previous headless mode was unverified |

## Queued (not in the current PR)

From #16, the user, 5 Dec:
1. A gate check that flags `write_text` in `checks/` without `newline=`, so the "test fixture CRLF on Windows" type is caught automatically.
2. A possible test pinning "a CRLF file shows as changed" (the git tools ignore `core.autocrlf` by design; after #16 no test covers line endings).

## Catch rate by reviewer (5 Dec)

- Vibe: real 6 (#8, #9, #10, #16 widened, #19, #29), false 7 (#3, #14, #20 ×4, the 6 Dec start-token re-alarm claim).
- Claude gate and scans: real 11 (#1, #2, #4, #6, #7, #12, #13, #16, #17, #18, #21; #10 shared), false 0.
- Codex: real 4 (#11, #15, #28 stop, #30 mutation check).
- Locked tests: real 1 (#5).
- 2026-12-08: host review rejected a real answer with blank lines between findings (fail closed); type: parser too strict; caught by the first live run; fixed.
- 2026-12-08: host review printed nothing on a Greek (cp1253) console because of one "é"; type: console encoding; caught live; fixed.
- 2026-12-08: Vibe said the junction test skips on Linux; false positive (junctions exist only on Windows, where it runs).
- 2026-12-08: Nightly report for 7 Dec, findings 1–3, flagged approved historical locks. Commits `9b0ba61` and `f25c899` record the owner's OK for the three paths. The current approval log starts later.
