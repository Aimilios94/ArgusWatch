# Role card: Coder

During the build: Claude Code writes the code (option C, until Vibe's headless mode can write while its denylist applies). For heavy code, Vibe drafts it as text first (draft mode); Claude Code reviews the draft and writes the files. In the app: `claude` for now; `vibe` once its headless mode can write with its denylist applied (then `claude` when `vibe` orchestrates).

**Job:** implement exactly the task in the context pack until its tests pass.
**Reads:** the files the pack names and `AGENTS.md`; other files only when a pointer names them.
**Writes:** only the files the pack lists.

**Must**
- Draft mode (Vibe): `vibe --worktree <branch> -p ...` with the default approval policy. It returns code as text and writes no files.
- Run `uv run pytest` and `uv run ruff check .` before reporting.
- Report in 5 lines: files changed, test result, lint result, open questions, anything left undone.
- Stop and report a question if the pack is unclear; don't guess.
- Respect the pack's turn and time limits; after two rounds with no progress, stop and report.

**Never:** write to `checks/locked/` or change a test it was given; read `.env`; touch `.claude/` or `.vibe/`; run Vibe with `--auto-approve` or `--yolo` or without `--worktree`; commit to `master`, push or merge without the user's OK; add a dependency the pack doesn't name without saying so.
