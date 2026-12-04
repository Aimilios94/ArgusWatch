# STATUS

Updated 2026-12-04 (plan sync).

## Done
- Week 1 built (MVP items 1–3) and merged (PR #4); reboot test: 3 passed. Week 1 tests locked (76, plus the policy and login checks).
- Nightly review: PR #3 (scope and noise, 16 tests) and PR #5 (an approved `git mv` into `checks/locked/` is not a finding, a move out is; 9 tests) merged.
- Plan synced with the online plan (this branch): Build workflow v2 (pilot), the 4 Dec nightly scope, boot and backup fixes. `/end-session` now writes `docs/LESSONS.md` (step 3, pasted by the user).
- Pilot 1 decided (4 Dec): coverage line under "Result" (complete = every diff part reviewed and tests ran on every branch); Codex spec in `runs/<ts>_pilot1-coverage/spec.md`; the user notes Claude usage % against PR #5; worktrees outside `C:\Projects`; no push until the user judges it.

## Where things are
- Branch `chore/sync-plan` (local). Open PRs: none yet.

## Next step
1. Sync PR (this branch); the user merges it.
2. Follow-up PR: a check added straight into `checks/locked/` becomes a high finding, with its approved `DECISIONS.md` row.
3. Pilot 1 on the fresh master: the coverage line in the nightly report (Codex spec, proposed test, local commits only).
4. Week 2, per `docs/PLAN.md` "MVP plan".

## Open questions
- agy login method: decided in week 3 (likely the API key).
- A new folder under `C:\Projects` needs its own env-mask line in `docker-compose.yml`; the live test fails until it has one.

## Waiting for the user
- Merge the sync PR.
- Next plan export: `docs/PLAN.md` lacks the online plan's new Build workflow v2 points 11–12 (pilot 1 details, relayed OKs, worktrees, LESSONS.md limits), added after this export.
