# checks/locked/

Approved tests. Each one is written before its code, approved by the user, then moved here
from `checks/proposed/<feature>/` with `git mv`, run only with the user's OK.

No agent writes here:
- Claude Code: deny rules + `.claude/hooks/guard_paths.py`
- Vibe: `.vibe/config.toml` denylist + a `git status` check after every run
- Worker container (from week 1): mounted read-only

Only the user changes or removes files here. Run: `uv run pytest checks/locked`
