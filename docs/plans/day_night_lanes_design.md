# Design: day lane and night lane (approved by the owner, 18 Dec 2026)

Goal: less waiting. Target: the owner's waiting under 25% of the time per PR.

## Day lane
- Quick check while working: ruff plus the tests of changed files. One command.
- One full gate per PR, on the final head (unchanged).
- Mutation by day only for risky code (hook, gate, locks, security, approvals): a sample capped at about 10 minutes.
  No day mutation for docs or normal code.
- While a check runs, the builder prepares the next task (brief, design, review) on another branch.
  Limit: there is one Codex clone, so only one Codex run at a time.

## Night lane
- A queue file holds jobs: full mutation, Astra check, extra test runs. Each job names a branch and head.
- The scheduled task wakes the PC and runs the queue. A missing report raises an alarm.
- A failed job reruns once. Pass on rerun: flaky (added to a flaky list). Two fails: real.
- For a real failure Codex may prepare one draft fix on a separate branch: time cap, budget ladder, one per failure.
- Morning report per PR: green, flaky or failed. Green PRs are merged by the owner in one go.
- Morning order: real failures first (use or drop the draft, 2-round limit), then normal work.

## Risky PRs
Hook, gate, lock, security and approval PRs open as Draft. The builder marks them ready only after their night
checks pass. A flaky result on a risky PR is not green until the owner accepts it. (GitHub does not let a Draft
PR be merged.)

## Also tracked
- Codex idle time. If it is high, propose a second Codex clone.
- Relay count: Dot's relay attempts, and how many were blocked by a missing or stale session ID (target zero).

## Owner as bottleneck
- After B and C the builder runs the gate and the lock prepare.
- `.claude/` installs stay with the owner: one install command per day.
- One approval list per day. A stop that cannot wait is still asked at once.

## Stays as safety
No merge or push at night. Night Codex code (drafts) never runs on the host before review: container tests only.
Locked tests change only by approved moves. Hook, gate, lock and security PRs keep the Astra check.
Secrets rules, the 2-round limit, the budget ladder and the Vibe review of the final head are unchanged.

## Changes to the rules
- AGENTS rule 20 and PLAN point 33: mutation before a lock only for risky code; day sample, full run at night.
- AGENTS rule 28: the night lane runs without asking; draft fixes within the budget ladder.
- AGENTS rules 13 and 14: daily install batch and daily approval list.
- New PLAN point: the two lanes, flaky handling, risky merge rule, workflow self-learning.

## Per agent (rule 26)
Claude Code plans, queues jobs, reads the morning report. Codex runs mutation and draft fixes. Astra runs the
independent check. Vibe reviews the lane changes and final heads; it runs no night job. Dot relays the report.

## Records, measure, review, revert (rule 15)
- Records per day: time per stage (build, quick check, gate, review, mutation, waiting for owner, waiting for
  tests), lane of each check, interruptions, approvals, `/away-tests` and `/recover` runs, night green, flaky and
  failed, drafts used or dropped with Codex cost, fix rounds.
- Measure: waiting share and time per PR, before and after. The baseline is taken from the first PRs that record it.
- Review: every 5 days with the agent scorecard, `_live/12 Workflow.md`: biggest bottleneck, faster or slower, 1 to 3
  proposals. Each finding is applied in the same or next PR, or gets the owner's no with a reason and review date.
  An open finding fails the closeout; 10 days undecided raises an alarm.
- Revert: anything causing more rework than it saves; each lane PR reverts on its own.

## Build order
1. L1: quick check, stage timing records, mutation rule.
2. L2: queue, night runner, morning report, reruns, flaky list, nightly fixes (timeouts, new commits only,
   temp-folder error).
3. L3: `/away-tests` and draft fixes.
4. L4: workflow review page and the closeout check for open findings.
