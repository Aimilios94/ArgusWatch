# Routing

Which tool, model and effort for which task type.
Written by Claude Code; `/end-session` adds at most 3 lines per session.
Cap: 150 lines.

| Task type | Tool | Model | Effort | Note |
|-----------|------|-------|--------|------|
| Spec, tests, first pass of hard code | Codex | gpt-6.2-astra | high | |
| Fix rounds | Codex | gpt-6.2-astra | medium | |
| Simple tools, docs, small fixes | Codex | gpt-6.2-sol | medium | |
| Plans, security decisions, findings above low, hooks/settings, approval questions | Claude | Opus | high | |
| Routine: gate (until `scripts/gate`), git, PR, summaries, approved small fixes | Claude | Sonnet (subagent) | medium | |
| Probes | Claude | Haiku | default | |
| Diff, test and spec reviews | Vibe | default | default | |

## Observed cost
- c1 astra high: 4.33M in (97% cached) / 15.6k out.
- c1 fix round 1 astra medium: 1.07M in / 4.8k out.
- c1 fix round 2 astra medium: 426k in / 3k out.
- c2 astra high: hit the 5-hour limit after ~5 min (usage before c2 not measured).
| Budget mode (PLAN 29) | Claude Sonnet medium orchestrates; Codex specs, tests, code; Vibe reviews | Sonnet | medium | on at weekly >85%, paid credits or the user's word |
| Split then route (PLAN 30) | Codex | astra for hard, sol for easy sub-tasks | high / medium | start cheap when unsure; escalate after 2 failed gates; log each split here |
| Result 6 Dec (PR #23) | Codex hard part astra high 68k; easy part and mutation check sol medium 45k to 81k; fix rounds astra medium 16k and 22k | astra / sol | high / medium | split by hard/easy worked; no escalation needed |
| Result 6 Dec (PR #26) | Codex | gpt-6.2-sol | medium (style fix low) | small code, tests and mutation checks: 9 runs, 194k tokens, no escalation |

## Mode comparison

Filled by `scripts/harvest_check.py` from `docs/USAGE.md` (averages per PR; PLAN point 37). Don't edit the block.

<!-- mode-comparison:start -->
| Mode | PRs | Claude tokens | Euros | Codex tokens | My minutes | Fix rounds | Gate failures | Vibe findings |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| budget | 5 | 8.90M | €6.24 | 0.22M (n=4) | 102 | 2.2 | 0.8 (n=4) | 5 (n=4) |
| normal | 2 | 80.60M | €5.32 | n/a | 320 | 3.5 | n/a | n/a |
<!-- mode-comparison:end -->

## Mode switches

One line per switch (PLAN point 39): date; from → to; usage at the switch; suggested by; the user's answer; changed afterwards.

## Weekly threshold

One line per week (PLAN point 40). Threshold now: 85%.
Line: week ending; threshold; % at the switch; ran out before the reset (paid €); unused % at the reset.

- 2026-12-07: Mistral (Vibe) is about 1% used (€1.62 of €255 this month): candidate for more Vibe reviews later.

## Swaps

One line per swap (PLAN point 45): date; role; from → to; reason; result; wait hours avoided.

## Capacity log

One line per task: date; task; size; model; estimate; real.

- 2026-12-07; usage script (PR A); small; Codex sol; 5h 10 / W 2; 5h 7 / W 1.
- 2026-12-07: Codex sol medium did a script, its tests and its mutation check in 3 runs per feature with no escalation.

## Orchestrator pilot

One line per session (PLAN point 47a): date; orchestrator; PR; gate passes/fails; fix rounds; cost; the user's manual steps for that PR.

- 2026-12-07; Claude (building the pilot); no PR yet; Linux gate pass, Windows tests pass; 2 fix rounds; about €5 and Codex 0.25M; user: 2 chat screen tests, 1 lock approval.

## Pilot part cap

One line per part (cap 250k Codex+Vibe tokens, cached input not counted): part; actual; cap.

- plan draft; Codex 52k; 250k.
- chat test (two turns); Codex about 14k; 250k.
- part 1 session_host (astra high build, sol medium 2 fix rounds and mutation); Codex 179k, Vibe 2 reviews (tokens not reported); 250k.
- 2026-12-07 capacity: part 1; Codex 5h estimate 15 points after 59%; real 4 (63%).
