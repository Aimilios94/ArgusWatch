# STATUS

Updated 2026-12-04 (nightly follow-up).

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3 (scope and noise) and PR #5 (approved `git mv` into `checks/locked/` not flagged, moves out flagged) merged.
- Plan synced (PR #6 merged; this branch brings the export with Build workflow v2 points 11–12). `/end-session` writes `docs/LESSONS.md` (step 3).
- This branch: a check added straight into `checks/locked/` is a high finding; an approved replacement (`git mv -f`) is a low "Locked check replaced"; the guard hook allows that exact `git mv -f`, so the user no longer copies locked files by hand.
- Pilot 1 decided (4 Dec): coverage line under "Result"; Codex spec in `runs/<ts>_pilot1-coverage/spec.md`; the user notes Claude usage % against PR #5; worktree outside `C:\Projects`; local commits until the user judges it.

## Where things are
- Branch `chore/nightly-locked-added` (local, not pushed). Open PRs: none.

## Next step
1. Follow-up PR (this branch); the user merges it.
2. Pilot 1 on the fresh master: the coverage line in the nightly report (Codex spec, proposed test, local commits only).
3. Week 2, per `docs/PLAN.md` "MVP plan".

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`; the live test fails until it has one.

## Waiting for the user
- OK to lock `test_nightly_locked_replaced.py`, push and open the follow-up PR.
- Send the 4 Dec DECISIONS rows (pilot 1, relayed OKs, locked-test flow) to the planning chat.
