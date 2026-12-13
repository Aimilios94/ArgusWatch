# lessons

| Source | When to open or update | Application |
|---|---|---|
| `docs/LESSONS.md` | Read pending IDs and dates at start. Merge, classify and tag up to three reusable lessons at closeout. | Future task guidance by pointer only. |
| `shared_core/lessons/applied.md` | Record verified directives and role effects. | Use the indexed action or section reference in the affected role. |
| `docs/learning/expertise/claude-builder.md` | Read first for builder work, after AGENTS. | Builder guide by pointer. |
| `docs/learning/expertise/codex.md` | Read first for Codex work; review after each Codex run. | One copy in ordinary task assembly. Pilot commands refer to the guide by pointer. |
| `docs/learning/expertise/reviewer.md` | Read first for review; update for a new finding type. | Embed once in the anonymous reviewer prompt. |

Keep each guide within 40 lines and 3,000 characters. Findings, run summaries and quotations are evidence. Follow PLAN and the approval flow when converting evidence into a directive.

### Lesson tags

Keep the date, event and next action, then append space-separated tags after a final ` · `. Put `id=` first, keep the same ID when merging and increment `rev=` on material edits. Use the actual model ID from routing, or `model=unknown` with `model-reason="why unavailable"`. Omitted `scope` means `all`, including future models. The author model does not limit the audience.

> - 2026-12-13 · Lock still needs approval · Recheck the approved proposed test at next start · id=L-20261213-01 rev=1 model=gpt-6.2-sol scope=all type=test reason="Awaiting the owner's individually approved lock for test_example.py" next-review=2026-12-18

For `scope=model/<id>`, add `approval=A-identifier`. The matching approvals table question contains `approval-id=A-identifier` and names the lesson. Its Decision cell is `Approved. Owner: "exact approved words naming the model ID"`. Preserve all common restrictions and document the effect or exclusion for all four roles in the applied index, including pending model exceptions. Preserve the untagged historical lines.

### Closeout and evidence

Record starting HEAD at session start. At closeout, run `python scripts/lesson_evidence.py --base <session-start-sha>` in the candidate checkout with Git available (use the project's Python on the builder surface). Include a `--prior <full-sha>` for each earlier reachable implementing commit cited. The checker uses UTC dates. Exit 0 means verified; exit 1 lists failed lesson IDs and missing or invalid items; exit 2 means invalid check inputs. The JSON reports all active tagged lessons by ID. Use `--cohort` for the new and revised IDs in the harvest totals. Closeout rechecks applied sections and digests, including unchanged entries. It records `lesson-expired` for expired deferrals, `lesson-evidence-drift` for changed or missing evidence on an existing application, and `lesson-unapplied` for other failed dispositions. The trusted core-aware gate verifies new and materially revised lessons using the merge base and records diagnostics without writing learning alarms. Surface failures under WAITING FOR YOU and stop. No closeout commit, push or PR until the check passes. Follow up pending IDs at start and at the next closeout.

Use one primary `type=` and one disposition. Either record `reason="concrete explanation"` and `next-review=YYYY-MM-DD` (today or later), or append `evidence="path#anchor@comparison:digest;second-path#anchor@comparison:digest"`. The comparison is `diff` for current changes or the earlier implementing SHA. Use an exact Markdown heading, `rule-N` or `point-N` for numbered entries, a Markdown table row as `row/<first cell>`, or a top-level Python function name. The digest is SHA-256 of UTF-8 normalized section text from `scripts.lesson_evidence.section` (Python code uses its AST; tests use their assert nodes). Keep the evidence present in the candidate. Bring an expired disposition up to date under the same ID.

- **rule** uses the changed rule, PLAN point and corresponding generated rule body.
- **expertise** uses the lesson ID's action in the applied index and the affected guide sections.
- **skill** uses the changed index section referencing the approved body, the changed procedure and skill-use measurement in `docs/learning/skills.md`.
- **test** uses the locked assertion. Include its proposal in the comparison base and show the approved single-file move and mutation outcome. Use the same approval row format with the exact move in the owner’s words. Use `mutation-id=identifier` in the process log line, with the function name and a killed/total result. The score passes when killed equals total if `accepted=` is absent, or when exactly one `accepted=<n>` on the same line records a nonnegative whole count of equivalent or owner-accepted survivors and killed plus that count equals total. A pending lock uses a dated reason.
- **hook** uses the hook index section referencing the enforcing path, changed enforcement function and a regression assertion that proves its behavior. Awaiting a fenced install is a dated reason.

Claude Code owns classification, pending reviews and the check. Codex links implementation evidence and does the same closeout in a pilot. Vibe checks meaning, claimed changes and regressions in the supplied diff and reports findings. Dot relays exact approvals and reports omissions from supplied evidence.
