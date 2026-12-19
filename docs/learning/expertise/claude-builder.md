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
- The guard hook reads plain words in shell text: put such text in a file written with the Write tool and run it by name, commit with `git commit -F`, and give worktrees plain names.
- Run `uv run ruff check --no-cache` on proposed tests before asking for the lock OK.
- Run proposed tests on Windows and in `linux_tests.sh` before asking for the lock OK.
- After `git checkout <commit> -- <files>` run `git restore --staged <files>`; check `git status --short` before every commit.
- Edit text holding backslashes with the Edit tool or a Python script, never sed.
- Before resolving an add/add conflict, diff both versions and check the result against master.

## Owner install commands

- Give the owner install commands as `.\scripts\migrate_shared_core.ps1 Install -ExpectedHead <sha> -Root <path>`, run from PowerShell in the repo; never `powershell -File`, which fails.
