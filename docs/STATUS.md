# STATUS

## For me
- Where we are: task counts and timeout isolation are in c5c84ac, which passed the Linux gate. Host review safety is in 0d183e6.
- Next: close the Codex connector exposure. Then resume the remaining work locally with commits and Linux gates.
- Waiting for you: commit and copy the approved Codex launcher, then verify the restarted session's tool list. Vibe review is parked for Claude.
- Costs: Claude credits €1.37, below the €3 floor. Mistral €1.96 of €255. Codex week 82%, session stop 91%.
- Open risks: connected apps were exposed outside the clone boundary, and the worker review path has not passed startup checks.

Updated 2026-12-08 (Codex gpt-6.2-sol medium, low: Claude).

## Done locally
- Clone branch `chore/pilot-leftovers` is based on `master` at `5fa6152`. Host tree clean and no open PRs at the 08:45 UTC start.
- `scripts/task_usage.py` captures real Codex counts excluding cached input. The first two task counts are in `docs/learning/routing.md`.
- `checks/proposed/nightly/test_nightly_timeout.py` writes to a temporary report directory. Its locked replacement needs separate approval after review.

## Next
- Codex launcher now uses `--disable apps --disable plugins --disable remote_plugin` and verifies empty local app/MCP inventories before starting its TUI. After the approved host copy, start fresh and verify the restarted model-facing tool inventory before work. Dot's ChatGPT connection stays available.
- Claude review preflight: `docker inspect --format '{{json .Mounts}}' arguswatch-worker-1`; select destination `/home/agent/.vibe`, then `docker volume inspect --format '{{json .Labels}}' <actual-name>`. Verify it is the intended Compose `cli-auth` volume and live settings enforce Ask with bypass and auto-approval disabled.
- On the verified trusted bind mount, test `docker exec -w /projects/ArgusWatch -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/projects/ArgusWatch arguswatch-worker-1 git rev-parse --git-common-dir`. If it passes, reuse the same per-process Git variables for the capped Ask/read-only worker probe. No global Git change or Vibe trust flag.
- For a committed candidate, run from the host main checkout: `uv run python scripts/session_host.py gate --branch chore/pilot-leftovers`. Check the per-commit clone report. Vibe review and the full gate wait for Claude after Wed 9 Dec 20:00 UTC.
- After connector isolation is verified, resume Astra Medium for the three-failed-nights rule. Recheck fit before each part and stop at 91% weekly.
- After Wed 9 Dec 20:00 UTC, Claude diagnoses the `master` timeout from the host's `runs/nightly/tests_timeout.log` and takes the vault script, its tests, dated balances and read-only Codex refresh for the board. Verify Claude per-task counts with a real transcript if possible. PR (d) stays the Claude-only baseline.
- After that merge, show the user before running: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`

## Open
- Last Claude balance €1.37. Pause paid Claude work until a fresh reading confirms room above the €3 floor.
- Vault until then: `python C:\Vault\tools\vault_sync.py`. Ask on 21 Dec if the vault was used.
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
- Dot: add `runs/usage/latest.json` to its Desktop Commander read scope.
