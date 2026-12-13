# Role notes

What each role is good and bad at, learned from real runs.
Written by Claude Code; `/end-session` adds at most 3 lines per session.
Cap: 150 lines.

## Codex (coder)
- No sockets in the sandbox.
- astra high used about half the 5-hour window on c1 and hit the limit 5 min into c2.
- Reports list skipped items honestly.
- Does not touch tests.
- sol medium did the gate warnings, mutation check and mutation fix in 42k to 81k tokens each; astra high did the hard first pass (68k) and astra medium the 2 small fix rounds (16k, 22k).
- Stops and reports instead of editing when the brief contradicts a locked test (36k tokens, no files changed).

## Vibe (reviewer)
- $0 per review.
- Strong on resource limits and contract mismatches.
- 2 false positives on 5 Dec (library API, test fixture): give fixture context.
- Works best with the diff inline and "do not read files".

## Claude (planner, gate)
- The guard hook blocks shell text naming fenced paths: run scripts by name and commit with `-F`.
- A Sonnet gate subagent costs about 50k tokens.

## Dot
- Checks STATUS every 30 min during a build.
- Resumes 5 min after a limit reset.
- 2026-12-09 · Claude Sonnet 5.5 (planned Opus) did a medium tool task with 9 Vibe reviews and about 10 fix rounds; slower on locked-test pins, which it hit only by running the gate.
- 2026-12-09 · Mistral Large 4 as reviewer: useful lows and one real medium; its output format varies, so give the format and an example in the prompt.
- 2026-12-12 · Codex gpt-6.2-sol medium, step 4a: good phase work and mutations; lint, newline and doc lines needed builder fixes (no Ruff or pytest offline).
- 2026-12-12 · Mistral Large 4 reviews did not notice missing design deliveries (two clean reviews); verification against the design stays the builder's job.
- 2026-12-13 · Claude Sonnet 5.5 medium as builder held five PRs in a day; it missed run summaries and the lesson check in a lock rehearsal.
- 2026-12-13 · Codex gpt-6.2-sol medium built the hard PR 2 without Astra; a recovery dead end needed a second fix round.
