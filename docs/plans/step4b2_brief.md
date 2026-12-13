# Step 4b.2: harvest, alarms and the gate (draft)

Draft. It holds the owner's requirements so far. The builder completes it after 4b.1 and shows it before launch.
Scope comes from `docs/plans/step4_shared_core_design.md` sections 5, 6, 8 and 10.

## Owner requirements, 13 Dec

1. **Lesson enforcement in the gate.** The gate FAILS if the PR adds or materially revises a lesson with neither
   an applied change nor a stated reason with a `next-review` date. It uses the 4b.1 check
   (`scripts/lesson_evidence.py`). This is in addition to the closeout check.
2. **Failed core-event writes.** `scripts/gate.py` may change to record them, so the `core-event-loss` alarm can
   count them.
3. **Nothing weakened.** Every `scripts/gate.py` change gets the line-by-line "nothing weakened" check from 4a.4
   before the builder commits it.
