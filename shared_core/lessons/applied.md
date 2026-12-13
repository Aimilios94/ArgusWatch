# Applied lessons

Record each verified directive and the role effects for any pending model exception under `## L-YYYYMMDD-NN`. Give the preventive action or its indexed section reference on an `- action:` line, then one nonempty `- builder:`, `- coder:`, `- reviewer:` and `- relay:` line with the effect or exclusion for that role. The reviewer checks meaning and preservation of shared restrictions. A common test or hook protects all roles through the gate.

For a locked test, also record `- lock-approval: A-identifier` and `- mutation: identifier`. The latter names a row or heading in `docs/learning/process.md` that identifies the test and its mutation outcome. An unapproved or uninstalled change belongs in the dated pending dispositions in `docs/LESSONS.md`.

## L-20261213-04

- action: Records (briefs, routing, approvals, process and their archives) go in their own records PR by default, never in a code PR.
- builder: Puts records on a records branch and keeps them out of the code PR.
- coder: Adds no record files to a code change unless the brief names them.
- reviewer: Flags record files in a code diff.
- relay: Relays the approvals for both PRs.

## L-20261213-08

- action: AGENTS rule 20: before asking for a lock, run the tests and the lesson check with the moves applied in a temporary copy.
- builder: run both in the rehearsal before the lock question.
- coder: in a pilot lead, run both; otherwise name tests in evidence by their current path.
- reviewer: flag evidence that points at a folder a lock will empty.
- relay: rehearses no locks, so no change.
