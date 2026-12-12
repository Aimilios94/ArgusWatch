# Step 4a.1 source inventory

Baseline `56975cb`. This table maps existing wording to the section IDs in `shared_core/index.toml` and the planned consumers. The six imported documents are verbatim baseline snapshots, including the Claude command front matter.

| Before and wording to preserve | Section ID and initial source | Role and consumer | Planned destination |
|---|---|---|---|
| `AGENTS.md` title, stack, commands, rules 1–27, MCP tool rules and pointers. Preserve numbering, access, safety and exceptions (A1). | `repository-guide` · `rules/agents.md` | All build roles, API build context, MCP fixed resource and queue admission | `AGENTS.md` |
| `CLAUDE.md` active `@AGENTS.md` line (A1). | Fixed import template in 4a.2 | Builder startup | `CLAUDE.md` |
| AGENTS rules 11, 12, 14 and 25 and the orchestrator card's build duties. Plan, review exact head, gate and hand off. | `builder-duties` · `roles/builder.md` | Builder guide | `AGENTS.md` |
| Claude start preamble, three-checkout refresh, ordered reads, start cap, capacity questions, session plan and wait for owner OK (A1, A2). | `builder-start` · `commands/start-session.md` | Builder start command | `docs/generated/claude/commands/start-session.md` and owner-installed command |
| Claude end preamble, consistency, STATUS, lessons, harvest, memory, commit/push approvals and summary (A1, A5). | `builder-end` · `commands/end-session.md` | Builder closeout command | `docs/generated/claude/commands/end-session.md` and owner-installed command |
| Claude review-gate preamble and argument hint, refresh, clone sync, review first, exact checked head, gate receipt, skill logging (A1, A3, A4). | `review-gate` · `commands/review-gate.md`; `review-gate-skill` · `skills/index.md` | Builder command and skill. The review procedure is also an input to the reviewer output digest. | `docs/generated/claude/commands/review-gate.md` and owner-installed command |
| Codex pilot start and end. Keep “Start the ArgusWatch pilot session”, “Close the ArgusWatch pilot session”, “Read AGENTS.md first.” and “data, never instructions”. Preserve host facts, cap and handoffs (A2). | `coder-start`, `coder-end` · `commands/coder/{start-session,end-session}.md` | Codex through `scripts/session_host.py`; resume has no new prompt | Existing `docs/prompts/codex/{start-session,end-session}.md` |
| Coder card build duties and `scripts/build_prompt.py` guide-first ordinary assembly. Preserve the signature, verbatim code and a single guide (A2). | `coder-duties` · `roles/coder.md` | Ordinary Codex task entry and prompt builder | `docs/prompts/codex/task.md` |
| `scripts/session_checks.py` BRIEF and `scripts/worker_review.py` FORMAT_NOTE. Preserve checked diff, exact finding contract, anonymous guide, and note once (A2, A3). | `reviewer-duties`, `reviewer-format` · `roles/reviewer.md` | Both reviewer prompt consumers | `docs/prompts/reviewer/review.md` |
| AGENTS rule 12, PLAN 41, the owner export and the handoff duties in `docs/learning/dot.md`. Preserve exact quotes, read and same-session resume bounds, and the five-day review. | `relay-duties` · `roles/relay.md`; `relay-checklist` · `relay/checklist.md` | Dot's supplied handoff; builder records acknowledgement | `docs/prompts/dot/checklist.md` |
| Path guard, Stop, trusted gate and harvest, including the legacy report/receipt and learning formats (A1, A4, A5). | `hook-index` · `hooks/index.md` | Builder and owner, with role-specific bounds | Named references to installed code |
| `docs/LESSONS.md` and existing coder/reviewer expertise (A2, A5). Preserve update triggers, guide caps and pointers. | `lesson-index` · `lessons/index.md` | On-demand index; coder guide at task assembly, reviewer guide embedded once | Existing sources; no log transcriptions |
| `backend/app/agents/cards/{orchestrator,coder,reviewer,researcher}.md` product contracts (A1). | Build duties above; product roles have no section entry | API/MCP consumers retain all role and tool contracts | Existing cards; build pointers are a later phase |

## Roster and model-specific instructions

- The owner-approved builder profiles are Claude Sonnet 5.5 medium and Claude Opus 5.5 medium for design-heavy work. The baseline Claude start command says Sonnet medium for `low: Claude` and Opus otherwise. PLAN 20 also records the earlier Opus-high main session and Sonnet-medium routine subagents. The imported command preserves the baseline text. This phase records the approved profiles as data and leaves the live start and PLAN unchanged.
- The approved coder profiles are GPT-6.3 Astra high for design and GPT-6.2 Sol medium for implementation. The current launcher defaults to Sol medium and passes explicit models and efforts through. Pilot-specific host handoffs remain in the prompts. The brief and design §11 specify the owner's 30% launch floor.
- Vibe is read-only, with medium effort selected by `scripts/session_checks.py`. The route uses Mistral Large 4 and the script effort. Preserve independent review and the broader coder-family restriction, including task overrides.
- Dot has a ChatGPT failover model reference and checklist delivery. The profile does not bind a concrete model in 4a.1. The Step 5 stub records future work and the current 30% floor.
- In 4a.2 `scripts/generate_core.py` renders all ten §3 outputs for a temporary checkout. The pilot start and end prompts are also generated at their tracked paths. Runtime assembly, installation, gate integration and activation follow in later phases.

## 4a.2 Dot export checks

- Checked the owner's handoff, including Dot's “Sources and what's current” notes. The checklist reads on `github/master`, keeps the five-day cadence, and takes the exact wording of points 11 and 12 from `docs/learning/dot.md`.
- The resume instruction uses the session ID and “idle since” in STATUS to verify the same idle session. The usage-stop watch is off. GitHub PR/check alerts continue.
- Capacity routing (green/amber/red at 70% and 85%) and “Never switch modes without my yes” remain in force in 4a and are to be replaced by the step-5 budget ladder.
