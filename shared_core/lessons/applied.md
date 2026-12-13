# Applied lessons

Record each verified directive and the role effects for any pending model exception under `## L-YYYYMMDD-NN`. Give the preventive action or its indexed section reference on an `- action:` line, then one nonempty `- builder:`, `- coder:`, `- reviewer:` and `- relay:` line with the effect or exclusion for that role. The reviewer checks meaning and preservation of shared restrictions. A common test or hook protects all roles through the gate.

For a locked test, also record `- lock-approval: A-identifier` and `- mutation: identifier`. The latter names a row or heading in `docs/learning/process.md` that identifies the test and its mutation outcome. An unapproved or uninstalled change belongs in the dated pending dispositions in `docs/LESSONS.md`.

## L-20261213-06

- action: AGENTS rule 11: merges and rebases run with directory-rename detection off, and the locked folder is checked before one is kept.
- builder: run `scripts/github_base.py` at session start so the setting is in all three checkouts; check the locked folder after a merge.
- coder: the Codex clone gets the same setting; run no merge that moves files into a locked folder.
- reviewer: flag a diff that adds or moves a file under `checks/locked/` without the recorded approval.
- relay: no merges, so no change.
