# Plan: budget-mode cleanup PR

Branch `chore/budget-mode-cleanup` (docs already committed in 8e97dd5). Written by Claude Code (Sonnet medium, budget mode); the code below is for Codex. Approved by the user on 6 Dec 2026 (list in `docs/learning/approvals.md`).

## Sub-tasks (split then route, PLAN point 30)

| # | Task | Files | Label | Model |
|---|------|-------|-------|-------|
| 1 | Nightly hang: kill the whole process tree on a test timeout; add a 2-hour hard cap in the launcher; delete the leftover temp folder. | `scripts/nightly_review.py`, `scripts/nightly_review.cmd` | hard | astra |
| 2 | Gate check: flag `Path.write_text(...)` / `.write_bytes` calls without `newline=` (and `open(..., "w")` without `newline=`) in changed `.py` files; same style as `scope_violations` (pure function + test). | `scripts/gate.py`, test in `checks/proposed/cleanup/` | hard | astra |
| 3 | `harvest_check`: start-token cap 20,000, counts our part only (PLAN point 31); read the new optional `mode` column of USAGE; docstring and text updated. Add `mode` to the USAGE run-table header and a `n/a`-tolerant cell (empty `mode` = skipped, never guessed). | `scripts/harvest_check.py`, `docs/USAGE.md`, tests in `checks/proposed/cleanup/` | hard | astra |
| 4 | Nightly findings capped at medium: no finding severity above `medium` is written (a failing branch test is `medium`); update the report text and test. | `scripts/nightly_review.py`, test | easy | sol |
| 5 | `.py` dialog: grep `scripts/`, `backend/`, `docker/`, `.vibe/` (read-only), `docs/` and `*.sh`, `*.ps1`, `*.cmd`, `*.vbs` for a command that runs a `.py` path directly as the first word (no `python` or `uv run python` in front) or opens one with `start`, `Invoke-Item`, `explorer`; fix each to call the interpreter explicitly (`uv run python <file>`). The dialog appeared on 5 Dec about 11:37 while `mutate.py` (login mutation check) and a manual nightly rerun ran. Report what was found, even if nothing. | any, found by the grep | easy | sol |
| 6 | `ruff format` on the 4 old files that still fail `ruff format --check` (find them with `uv run ruff format --check .`); no other change. | those 4 files | easy | sol |

Escalation: start cheap when unsure; escalate to astra after 2 failed gates. Max 2 fix rounds per part (PLAN point 22).

## Rules for Codex

- Do not touch `checks/locked/`, hooks, `.claude/`, `.vibe/`, `.env`. New tests go to `checks/proposed/cleanup/`.
- LF line endings; `write_text(..., newline="\n")`.
- Stay in the listed files. Anything else: stop and say so.

## Done when

- `uv run pytest` and `uv run pytest checks/proposed` green (Windows and Linux, `sh scripts/gate.sh`); `uv run ruff check .` and `uv run ruff format --check .` clean.
- The nightly test run, started with a deliberately hanging child process in a test, ends within its timeout and leaves no child process.
- Vibe reviews the diff; Claude reads its findings and fixes only what fails.

## Learning hook (rule 15)

Records: fix rounds and tokens per sub-task in `docs/USAGE.md` (mode column) and routing choices in `docs/learning/routing.md`. Measured by Dot's 5-day review (split vs not split; nightly runs ending before 04:00). Reverted by `git revert` of the PR.
