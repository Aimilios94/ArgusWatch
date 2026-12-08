# STATUS

## For me
- Where we are: 8a24afd closes the Codex connector exposure in this session. Its Linux gate failed (1006 passed, 40 failed, 16 skipped) on locked tests for the old launchers.
- Next: lock the two approved launcher test replacements and commit the bookkeeping. All 14 mutations were killed, seven per file.
- Waiting for you: run the two approved moves and commit on the host. Worker review of 8a24afd was clean with no findings.
- Costs: last Claude credits €1.37, below the €3 floor. Last Mistral spend €1.96 of €255. Codex week 84% at 12:06 UTC, owner-approved session stop 95%.
- Open risks: the clean worker review covers 8a24afd. The new commit needs a clean worker review through the host receipt writer before the full gate.

Updated 2026-12-08 (Codex gpt-6.2-sol medium, low: Claude).

## Done locally
- Clone `chore/pilot-leftovers` is based on `master` at `5fa6152`, with no open PRs in the host snapshot. The copied launchers are local changes on host `master`: `scripts/session_checks.py` (0d183e6) and `scripts/session_host.py` (8a24afd). Reconcile those copies before merging or updating the main checkout.
- 0d183e6 requires explicit Ask and `read_file` for Vibe. 8a24afd disables apps, plugins and remote plugins, checks empty runtime inventories, and the restarted session exposes no connector or MCP server tools.
- The two safety-only Windows exceptions covered the capped Vibe startup check at 0d183e6 and the isolated Codex startup at 8a24afd. Regular review, test locking, the full gate and release still follow the pilot rules.

## Next
- Worker review of 8a24afd: Mistral Large 4, Medium, 156.0 s and 51,594 reported tokens. The clone report is `runs/host/worker_review_8a24afd.txt`.
- The owner approved the moves of `checks/proposed/orchestrator/test_session_checks.py` and `checks/proposed/orchestrator/test_session_host.py` to their corresponding locked paths after mutation testing. The nightly timeout replacement remains a separate lock.
- From the main checkout use `uv run --no-env-file python C:/Worktrees/ArgusWatch-codex/runs/host/worker_review.py --branch chore/pilot-leftovers --commit <full-sha>` to review the new commit through the worker and record its receipt. Run the full Linux and Windows gate with only the two approved locked paths, then read `runs/host/<commit>.txt` in the clone. The owner publishes after the full gate passes.
- Nightly findings 1–3 from 7 Dec were approved locks. The three-failed-nights rule remains open. Use `/model` → gpt-6.2-astra, medium, for a small slice that fits with the 10-point reserve.
- After Wed 9 Dec 20:00 UTC, Claude diagnoses the `master` timeout from the host's `runs/nightly/tests_timeout.log` and takes the vault script, its tests, dated balances and read-only Codex refresh for the board. Verify Claude per-task counts with a real transcript if possible. PR (d) stays the Claude-only baseline.
- After that merge, show the user before running: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`

## Open
- Last Claude balance €1.37. Pause paid Claude work until a fresh reading confirms room above the €3 floor. Windows Vibe startup and diagnostics remain parked for Claude.
- Vault until then: `python C:\Vault\tools\vault_sync.py`. Ask on 21 Dec if the vault was used.
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
- Dot: add `runs/usage/latest.json` to its Desktop Commander read scope.
