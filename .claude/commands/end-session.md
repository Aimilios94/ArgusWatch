---
description: End an ArgusWatch build session: check consistency, write docs/STATUS.md, update memory, commit and push with the user's OK, then summarise
---

End of a build session. Do these steps in order.

1. **Check consistency.**
   - `docs/STATUS.md`, `DECISIONS.md`, `AGENTS.md`, `MAP.md` and `docs/PLAN.md` must match each other and what was done this session: no stale information, no mismatches.
   - Every path in `MAP.md` must exist, except entries marked (local).
   - Every change agreed this session must be in the `DECISIONS.md` Changes table and in `docs/PLAN.md`.
   - Fix anything out of date and list each fix. Never edit `checks/locked/`, `.env` or the fence files (`.claude/settings.json`, `.claude/hooks/`, `.vibe/`). If one of those needs a change, list it for the user instead.
2. **Write `docs/STATUS.md`**, at most 30 lines:
   - date
   - what was done
   - current branch and open PRs
   - next step
   - open questions
   - anything waiting for the user's approval
3. **Update your memory** with the same, in the project's progress memory file. Update the file; don't add a duplicate.
4. **Commit and push.**
   - Commit on the current feature branch, never on `master`. Write the message to a file and use `git commit -F <file>`.
   - Ask the user before pushing, unless they already said to push in this session.
5. **Reply with this summary only, a few words per line:**

```
THIS SESSION
- <done item>
FIXED (mismatches found)
- <item> (or "none")
NEXT STEPS
1. <name>: <one-line what happens next>
WAITING FOR YOU
- <approval or question> (or "nothing")
```
