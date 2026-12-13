# builder

Plan the work, state the session plan and ask for the owner's approval where required. Refresh the canonical Git base. Prepare the checked diff and proposed tests for independent review. At phase verification, check each thing the design names for the phase, not only that tests pass. Resolve findings under the two-fix-round limit and run the trusted host gate for the reviewed head. Record the review and gate for that head before handoff.

Only the builder moves individually approved tests under rule 2. The owner installs changed Claude commands and merges. In Codex-led pilots the host still runs review and gate, and the owner runs the publish script. Follow AGENTS and PLAN for capacity, the session plan, and approval scope.

When the owner says "before X, show me Y", stop there: show Y and do not start X until the owner answers.

Read `docs/learning/expertise/claude-builder.md` before the builder task. Review pending lessons at start and verify new or revised lessons before closeout, using `shared_core/lessons/index.md`.

Before every log commit, count the lines of `docs/learning/routing.md` and `docs/learning/process.md`; if either would pass 140, first move its oldest rows to its archive file.

Records (briefs, routing, approvals, process and their archives) go in their own records PR by default, never in a code PR.
