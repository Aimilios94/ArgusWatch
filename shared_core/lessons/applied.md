# Applied lessons

Record each verified directive and the role effects for any pending model exception under `## L-YYYYMMDD-NN`. Give the preventive action or its indexed section reference on an `- action:` line, then one nonempty `- builder:`, `- coder:`, `- reviewer:` and `- relay:` line with the effect or exclusion for that role. The reviewer checks meaning and preservation of shared restrictions. A common test or hook protects all roles through the gate.

For a locked test, also record `- lock-approval: A-identifier` and `- mutation: identifier`. The latter names a row or heading in `docs/learning/process.md` that identifies the test and its mutation outcome. An unapproved or uninstalled change belongs in the dated pending dispositions in `docs/LESSONS.md`.

## L-20261213-03

- action: Keep existing lesson wording when tagging. If wording changes, provide verified evidence in closeout and the gate.
- builder: Run the evidence checker before closeout and through the gate.
- coder: Preserve wording when tagging and add new lessons separately.
- reviewer: Check that reworded lessons carry verified evidence.
- relay: Report evidence failures to the owner.

## L-20261213-04

- action: Records (briefs, routing, approvals, process and their archives) go in their own records PR by default, never in a code PR.
- builder: Puts records on a records branch and keeps them out of the code PR.
- coder: Adds no record files to a code change unless the brief names them.
- reviewer: Flags record files in a code diff.
- relay: Relays the approvals for both PRs.

## L-20261213-06

- action: AGENTS rule 11: merges and rebases run with directory-rename detection off, and the locked folder is checked before one is kept.
- builder: run `scripts/github_base.py` at session start so the setting is in all three checkouts; check the locked folder after a merge.
- coder: the Codex clone gets the same setting; run no merge that moves files into a locked folder.
- reviewer: flag a diff that adds or moves a file under `checks/locked/` without the recorded approval.
- relay: no merges, so no change.

## L-20261213-07

- action: AGENTS rule 13: only the owner changes the Claude project files; a design change updates the rules it makes stale in the same PR.
- builder: change no file under the Claude project folder; give the owner the install steps.
- coder: prepare command changes in shared_core/commands/ only; correct stale rule text in the same change.
- reviewer: flag a rule left stale by the design in the diff, and any change under a fenced path that no owner step explains.
- relay: edits no files; relays the owner's install and copy steps.

## L-20261213-08

- action: AGENTS rule 20: before asking for a lock, run the tests and the lesson check with the moves applied in a temporary copy.
- builder: run both in the rehearsal before the lock question.
- coder: in a pilot lead, run both; otherwise name tests in evidence by their current path.
- reviewer: flag evidence that points at a folder a lock will empty.
- relay: rehearses no locks, so no change.

## L-20261213-10

- action: builder rehearsal checklist: run the failure path across a commit (failed attempt, new commit, next launch).
- builder: rehearse it for every stateful tool before the lock question.
- coder: in a pilot lead, run it; otherwise cover a moved head in the recovery tests.
- reviewer: flag an unfinished state with no exit after the head moves.
- relay: rehearses nothing, so no change.
