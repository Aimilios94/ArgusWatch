# hooks

| Trigger | Enforcing path | Expected result | Refusal or diagnostic |
|---|---|---|---|
| Guarded file or shell operation | `.claude/hooks/guard_paths.py` | Allow scoped operations and the authorized single-file lock command forms. | Deny fenced edits, path escapes, unsafe CLI flags and unapproved command forms. |
| Builder stops | `.claude/hooks/stop_gate.py` | Find a passing gate or matching host receipt for the head when needed. | Block a finish claim when required evidence is missing, invalid or stale. |
| Review and gate the checked head | `scripts/session_checks.py` and `scripts/gate.py` | Apply existing scope, lock, newline, parity, lint and test checks and record the result. | Refuse invalid base, scope or receipt and fail a check that does not pass. |
| Closeout harvest | `scripts/harvest_check.py` | Record new alarms and report skipped data and review triggers. | Report malformed inputs and missing watches; retain deduplication and dry-run behavior. |
| Closeout lesson validation | `scripts/lesson_evidence.py` | Verify changed anchors or dated dispositions for tagged lessons. | Stop closeout on missing or false evidence, malformed input or expired deferrals. |
