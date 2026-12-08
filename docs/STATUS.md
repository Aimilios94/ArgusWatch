# STATUS

## For me
- Where we are: PR #33 merged. Codex task counts and the proposed nightly timeout test pass locally.
- Next: resume Codex on Astra Medium for the three-failed-nights rule. Review the initial two changes on their own commit.
- Waiting for you: host-side commit, gate and review handoff, and fresh readings before paid work.
- Costs: Claude credits €7.91 and Mistral €1.96 of €255 at 02:20 UTC. Codex week 75%, session stop 91%.
- Open risks: nightly review coverage is partial, and the publish script has yet to make a real push.

Updated 2026-12-08 (Codex gpt-6.2-sol medium, low: Claude).

## Done locally
- Clone branch `chore/pilot-leftovers` is based on `master` at `5fa6152`. Host tree clean and no open PRs at the 08:45 UTC start.
- `scripts/task_usage.py` captures real Codex counts excluding cached input. The first two task counts are in `docs/learning/routing.md`.
- `checks/proposed/nightly/test_nightly_timeout.py` writes to a temporary report directory. Its locked replacement needs separate approval after review.

## Next
- For a committed candidate, run from the host main checkout: `uv run python scripts/session_host.py gate --branch chore/pilot-leftovers`, then `uv run python scripts/session_host.py review --branch chore/pilot-leftovers`. Check the per-commit host result after each. Run the full gate only after a clean review.
- Owner approved Astra Medium for the three-failed-nights rule. Resume with `uv run python scripts/session_host.py resume --model gpt-6.2-astra --effort medium`. Fit at 75% weekly: medium estimate +5 points, plus 10-point reserve = 90%. The projected use before reserve is 80%, below the 91% stop. Refresh before starting.
- After Wed 9 Dec 20:00 UTC, Claude diagnoses the `master` timeout from the host's `runs/nightly/tests_timeout.log` and takes the vault script, its tests, dated balances and read-only Codex refresh for the board. Verify Claude per-task counts with a real transcript if possible. PR (d) stays the Claude-only baseline.
- After that merge, show the user before running: `schtasks /Create /TN "ArgusWatch Vault Sync" /SC HOURLY /TR "C:\Users\aimilios\AppData\Local\Python\pythoncore-3.14-64\pythonw.exe C:\Vault\ArgusWatch\scripts\vault_sync.py" /F`

## Open
- Balance estimate: €7.91 at 02:20 UTC; rate €0.60/M, margin 30%; monthly cap €82 (€69.21 used at 01:25).
- Vault until then: `python C:\Vault\tools\vault_sync.py`. Ask on 21 Dec if the vault was used.
- Hook gap (low): `| "sh"` / `| env sh`. Parked: findings #23, #24. Week 3: codex queue consumer, agy login, run caps.
- Dot: add `runs/usage/latest.json` to its Desktop Commander read scope.
