# STATUS

## For me

- Where we are: PR #34 merged at 576fc81. The main checkout is clean after the owner restored the two copied launchers.
- Next: prepare the two proposed test locks. Claude resumes the parked work after Wed 9 Dec at 20:00 UTC, subject to fresh capacity and credit readings.
- Waiting for you: file-specific approval for the task-usage test and the nightly timeout test after review and mutation checks.
- Costs: Codex weekly 86% at closeout sampling. Last Claude credits €1.37. Last Mistral spend €1.96 of €255. Fresh Claude and Mistral balances are pending.
- Open risks: the Windows single-test wrapper can lose the exit code (#57), and the host gate has no subprocess deadline (#56).

Updated 2026-12-08 (Codex gpt-6.2-sol medium, low: Claude). Closeout branch: chore/pilot-closeout.

## Done

- PR #34 ships per-task Codex counts, safer launcher and reviewer startup, and the Windows oversized Git diff fix. The connector-isolated session exposed no connector or MCP server tools.
- 9d9be8a passed the full gate (Windows 1049 passed, 41 skipped. Linux 1074 passed, 16 skipped). The focused Windows regression test passed in 5.67 s. The two approved launcher test replacements were locked in 06ca93f.
- The owner restored scripts/session_checks.py and scripts/session_host.py in the main checkout. Nightly findings 1–3 from 7 Dec were approved locks.

## Next

- Review and mutation-check checks/proposed/orchestrator/test_task_usage.py and checks/proposed/nightly/test_nightly_timeout.py before requesting separate file-specific lock approval.
- Claude after Wed 9 Dec 20:00 UTC: review Windows Vibe startup and diagnostics, bound the host gate and verify process-tree cleanup (#56), and fix the single-test wrapper exit-code capture (#57). Diagnose the master nightly timeout from runs/nightly/tests_timeout.log.
- Claude also takes vault sync and tests, dated balances and read-only Codex refresh for the board. Verify Claude per-task counts from a real transcript if available. PR (d) stays the Claude-only baseline. Paid Claude work waits for a fresh reading above the €3 floor.
- The three-failed-nights rule remains open for Codex Astra Medium when a slice fits. Keep using the local vault script until reviewed vault sync merges. Ask on 21 Dec whether the vault was used.
- Other parked work: hook gap for quoted and env-prefixed shell pipes, findings #23 and #24, and Week 3 queue, login and run caps. Dot still needs read scope for runs/usage/latest.json.
