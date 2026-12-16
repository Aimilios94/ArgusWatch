# Dot self-reports

At each 5-day review Dot writes a short "Dot self-report"; the builder copies it here at the next /end-session
(Dot is read-only in the repo). Facts only, no secrets or log excerpts. Cap: 150 lines.
The builder supplies the versioned [Dot review checklist](../prompts/dot/checklist.md) and records Dot's acknowledgement when its digest changes.
Review checklist point 10: report the mode comparison table in
`routing.md` (cost, minutes, fix rounds, gate failures, Vibe findings per mode) and the PR count per mode.
Review checklist point 11 (PLAN point 54): each merged PR had `runs/host/<head sha>/full_gate.json`; list the findings accepted with `--accept-finding` and the `--docs-only` PRs. When relaying a yes for a gate, quote the exact gate command.
Review checklist point 12: read `docs/learning/skills.md` (uses per skill, rounds, failures by step, scratch .sh use); after 5 uses of a skill, check that the builder proposed keep, change or drop.
Mode switches (PLAN points 39, 40): at usage above the threshold or a reset, send the user a brief; usage comes from
the user's screenshots; never switch without the user's yes.

Scope now (PLAN point 41): phone approval cards; PR and check alerts every 30 minutes; the 5-day review; mode briefs. Desktop Commander: read
STATUS and handoff files and resume the same builder session only, plus the usage file `runs/usage/latest.json` (read only).

Accepted suggestions:
- 7 Dec 2026: the usage script (Dot's finding), built as `scripts/usage.py` (PLAN point 42).
- 15 Dec 2026 (Dot's 14 Dec review, all three accepted): (1) the trend baseline counts merged PRs only, and each merged PR logs its first full-gate result and the owner's minutes; "PR trends count merged PRs" moves up to the first cleanup PRs. (2) The known-limit regression check starts with one repeatedly missed boundary (the limit and one over), then compares the next 3 to 5 runs before broadening. (3) Exact-list approval cards and narrow alerts stay as they are. Also: the by-task-type mode recommendation goes into step 7, and start-up context size (5.1k to 7.2k) is a watched trend in the harvest.

Checklist acknowledged: 16 Dec 2026, digest `90880ac2b1c53d87942acc64207ce1a2ba039d7221cb03053b234f4fa65775b4` (matches github/master); next review 19 Dec 09:00 UTC (owner confirmed).

Check-in gaps:
- 6 Dec 2026: Dot's instructions had out-of-date thresholds.
- 6 Dec 2026: Dot's instructions had the old role split (now: Codex codes, Vibe reviews, Claude plans and gates).

Revert rules:
- low acceptance: under half of Dot's suggestions accepted over 3 reviews in a row → shrink Dot's review checklist;
- 2 missed or failed resumes → back to manual resumes until the user re-approves Dot's resumes.

Dropping a check from Dot's review needs the user's yes and shows in HARNESS CHANGES. A dropped check is never
unwatched: `scripts/harvest_check.py` gets a watch alarm for its area first, and if that alarm fires the check goes
back to Dot. Paused checks are listed below and reconsidered at every 4th review. Data collection never stops.

| Review date | Suggestions made / accepted | Resumes done / missed / failed | Relays | Mistakes |
|-------------|-----------------------------|--------------------------------|--------|----------|

No reports yet: the first comes with Dot's first 5-day review.

For the fourth-review inventory, record explicit decisions in a run summary, Dot review report, skill-use log or decision log as `Learning use: YYYY-MM-DD | docs/learning/<path> | <decision affected>`. Use the review date. Record `Learning review coverage: YYYY-MM-DD` when the review evidence has been gathered. Copies, file edits and automated listings are excluded from use counts.

## False alarms

Alarms from `docs/learning/alarms.md` that turned out false (Dot or the builder logs them). Over half false for an
alarm → loosen or drop it (the user's yes, HARNESS CHANGES).

| Date | Alarm | Subject | Why false |
|------|-------|---------|-----------|

## Paused checks

| Check | Paused on | Watch alarm | Reconsider at |
|-------|-----------|-------------|---------------|
