# Fix rounds

AGENTS rule 29. One row per task that needed a fix round. Cap: 150 lines. Each fix run also notes in its row whether earlier proposed tests broke (target 0; L-20261218-01).

From 18 Dec (ladder, PLAN 61): one row per round, in the table's last column text: task type, model, effort, round, cause (brief or work) and result, plus "variants: yes/no". Older rows keep their format.

| Date | Task | Task kind | Model | Fix rounds | Chosen after round 2 | Worked? |
|------|------|-----------|-------|------------|----------------------|---------|
| 2026-12-13 | Guide rename (#56) | rule and fence change with tests | Codex GPT-6.2 Sol medium | 2 (pointer test, guard cases) | before the rule | gate passed |
| 2026-12-13 | Step 4b.3 (#57) | shared-core enforcement | Codex GPT-6.2 Sol medium (round 1), Claude Sonnet 5.5 medium (round 2) | 2 (guide landings, lesson paths after the lock) | before the rule | gate passed |
| 2026-12-13 | Step 5 PR 2 (#62) | stateful host script with tests | Codex GPT-6.2 Sol medium | 2 (8 mutation gaps, launcher stuck after a failed attempt) | owner approved round 2 beforehand | yes: review clean, gate passed |
| 2026-12-15 | Step 5 PR 3 (#64) | trusted host helper with tests | Codex GPT-6.2 Sol medium | 2 (a gate edit outside the brief; 52 mutation gaps) | owner approved round 2 beforehand | yes: review clean, gate passed |
| 2026-12-17 | Guard hook fix (no PR yet) | safety hook with tests | Codex GPT-6.2 Sol medium | 4 (rounds 3 and 4 the owner's choice) | owner: narrow the rule, round 4 | no: independent check found newly allowed writes; owner, 17 Dec: option B (three fixes only), then C (OS or container protection) |
| 2026-12-17 | Hook three fixes (no PR) | safety hook with tests | Codex GPT-6.2 Sol medium | 1 (tests only) | owner: one round, then stop | no: tests reached 91.5%, then the independent check failed the hook |
| 2026-12-17 | Hook two fixes (no PR) | safety hook with tests | Codex GPT-6.2 Sol medium | 0 (removal run) | owner set it beforehand: any failed check means drop (B) | dropped: independent check failed it |
| 2026-12-18 | Session-state PR 1 (no PR yet) | host scripts with tests | Codex GPT-6.2 Sol medium | 1 (63 mutation survivors, tests only) | asked before round 2 (Astra FAIL, 8) | pending |
| 2026-12-18 | Session-state PR 1, round 2 (no PR yet) | host scripts with tests | Codex GPT-6.2 Sol medium | 2 of 2 (7 findings fixed; Astra re-check on 79cca53: FAIL, 9 variants, 2 high; variants: yes) | owner: split. The launcher locked-test check moves to its own branch `feat/locked-test-check` (design later, from git's file list); session state gets one last simplification round (Sol high; one state file, one lock, per-session closeout input), then review and one Astra check | no: round 3 plus two corrective runs; the last Astra check on 59bc41a still failed with 9 findings (4 high) and the owner parked PR 1 on 18 Dec (variants: yes; earlier tests broke once, from my brief wording); a tiny session-ID PR replaces it |
| 2026-12-18 | Quick check L1a (#78), mutation round | host script with tests | Codex GPT-6.2 Sol medium | 1 of 1 (tests only, mutation gaps) | no ask needed | yes: 89/89, review clean, gate pass; variants: no |
| 2026-12-18 | Quick check L1a (#78), fix round 1 | host script with tests | Codex GPT-6.2 Sol medium (rule 29a; round 2 not needed) | 1 (cause: brief; child timeouts, secret-file rule) | none: review clean, gate pass, 43 tests on Windows | yes; variants: no |
