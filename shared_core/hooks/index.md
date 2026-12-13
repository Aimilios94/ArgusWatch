# hooks

| Trigger | Enforcing path | Expected result | Refusal or diagnostic |
|---|---|---|---|
| Guarded file or shell operation | `.claude/hooks/guard_paths.py` | Allow scoped operations and the authorized single-file lock command forms. | Deny fenced edits, path escapes, unsafe CLI flags and unapproved command forms. |
| Builder stops | `.claude/hooks/stop_gate.py` | Find a passing gate or matching host receipt for the head when needed. | Block a finish claim when required evidence is missing, invalid or stale. |
| Review and gate the checked head | `scripts/session_checks.py` and `scripts/gate.py` | Apply existing scope, lock, newline, parity, lint and test checks and verify new or revised lessons against the merge base. | Refuse invalid base, scope or receipt. Fail invalid lesson evidence without writing learning alarms. |
| Closeout harvest | `scripts/harvest_check.py` | Record PR trends, recurring findings, lost instrumentation and first-pass practices. Report Dot’s fourth-review evidence. | Report malformed inputs and missing watches; retain deduplication and dry-run behavior. |
| Closeout lesson validation | `scripts/lesson_evidence.py` | Verify dated dispositions and recheck all applied sections and digests. Require verified evidence for reworded lessons in closeout and the gate. | Stop closeout on invalid evidence or expired deferrals and record deduplicated lesson alarms. |
