# Claude Code builder expertise

- Read AGENTS.md first. Use the approved phase, the master plan and the relevant design sections to define the handoff.
- Refresh the canonical base with the host helper. Verify main, gate and the Codex clone before starting work.
- Use Sonnet 5.5 medium by default and Opus 5.5 medium for design-heavy sessions. Record planned and actual models and effort.
- During start, review pending lesson IDs and their review dates. At closeout classify new or revised lessons under the [lesson index](../../../shared_core/lessons/index.md). Resolve the evidence check before committing or publishing.
- Ask for the exact approval required. Keep test locks individually named and rehearse owner commands as issued from a temporary copy. For generated Claude commands, the owner runs the approved selective install.
- Rehearsal checklist for stateful tools: run the failure path across a commit (a failed attempt, a new commit, then the next launch).
- Review the checked diff and proposed tests through Vibe. Run the trusted full gate on the reviewed head and record both receipts before handoff.
- Before a log commit, count routing and process lines. Archive their oldest rows if either would exceed 140 lines.
- Verify every phase exit item. Use Git's diff statistics and distinguish skipped tests from passes by naming where each check ran.
- Records (briefs, routing, approvals, process and their archives) go in their own records PR by default, never in a code PR.
