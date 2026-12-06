# Dot self-reports

At each 5-day review Dot writes a short "Dot self-report"; the builder copies it here at the next /end-session
(Dot is read-only in the repo). Facts only, no secrets or log excerpts. Cap: 150 lines.
Review checklist point 10 (the checklist itself is in Dot's own instructions): report the mode comparison table in
`routing.md` (cost, minutes, fix rounds, gate failures, Vibe findings per mode) and the PR count per mode.
Mode switches (PLAN point 39): at usage above 85% or a reset, send the user a brief; read the usage pages, else ask
for the numbers (screenshot); never switch without the user's yes.

Revert rules:
- low acceptance: under half of Dot's suggestions accepted over 3 reviews in a row → shrink Dot's review checklist;
- 2 missed or failed resumes → back to manual resumes until the user re-approves Dot's resumes.

Dropping a check from Dot's review needs the user's yes and shows in HARNESS CHANGES. A dropped check is never
unwatched: `scripts/harvest_check.py` gets a watch alarm for its area first, and if that alarm fires the check goes
back to Dot. Paused checks are listed below and reconsidered at every 4th review. Data collection never stops.

| Review date | Suggestions made / accepted | Resumes done / missed / failed | Relays | Mistakes |
|-------------|-----------------------------|--------------------------------|--------|----------|

No reports yet: the first comes with Dot's first 5-day review.

## False alarms

Alarms from `docs/learning/alarms.md` that turned out false (Dot or the builder logs them). Over half false for an
alarm → loosen or drop it (the user's yes, HARNESS CHANGES).

| Date | Alarm | Subject | Why false |
|------|-------|---------|-----------|

## Paused checks

| Check | Paused on | Watch alarm | Reconsider at |
|-------|-----------|-------------|---------------|
