# Fix rounds

AGENTS rule 29. One row per task that needed a fix round. Cap: 150 lines.

| Date | Task | Task kind | Model | Fix rounds | Chosen after round 2 | Worked? |
|------|------|-----------|-------|------------|----------------------|---------|
| 2026-12-13 | Guide rename (#56) | rule and fence change with tests | Codex GPT-6.2 Sol medium | 2 (pointer test, guard cases) | before the rule | gate passed |
| 2026-12-13 | Step 4b.3 (#57) | shared-core enforcement | Codex GPT-6.2 Sol medium (round 1), Claude Sonnet 5.5 medium (round 2) | 2 (guide landings, lesson paths after the lock) | before the rule | gate passed |
| 2026-12-13 | Step 5 PR 2 (#62) | stateful host script with tests | Codex GPT-6.2 Sol medium | 2 (8 mutation gaps, launcher stuck after a failed attempt) | owner approved round 2 beforehand | yes: review clean, gate passed |
| 2026-12-15 | Step 5 PR 3 (#64) | trusted host helper with tests | Codex GPT-6.2 Sol medium | 2 (a gate edit outside the brief; 52 mutation gaps) | owner approved round 2 beforehand | yes: review clean, gate passed |
