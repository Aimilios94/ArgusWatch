---
description: End an ArgusWatch build session: check consistency, write docs/STATUS.md, update memory, commit and push with the user's OK, then summarise
---

End of a build session. Do these steps in order.

1. **Check consistency.**
   - `docs/STATUS.md`, `DECISIONS.md`, `AGENTS.md` and `MAP.md` must match each other and what was done this session: no stale information, no mismatches.
   - Every path in `MAP.md` must exist, except entries marked (local).
   - Every change agreed this session must be in the `DECISIONS.md` Changes table.
   - Never edit `docs/PLAN.md`: the online plan is the only master copy, and `docs/PLAN.md` is replaced only by the user's export. Where `docs/PLAN.md` and this session's decisions disagree, list it for the user instead.
   - Fix anything out of date and list each fix. Never edit `checks/locked/`, `.env` or the fence files (`.claude/settings.json`, `.claude/hooks/`, `.vibe/`). If one of those needs a change, list it for the user instead.
2. **Write `docs/STATUS.md`**, at most 30 lines:
   - date
   - what was done
   - current branch and open PRs
   - next step
   - open questions
   - anything waiting for the user's approval
3. **Write `docs/LESSONS.md`** (create it the first time, and add it to `MAP.md` in the same commit):
   - Add at most 3 lessons from this session, one line each: date · what happened · what to do next time. Only lessons that change how a later task is done; skip one-offs.
   - Never secrets, keys, full logs or private file contents.
   - Merge a lesson into an existing line instead of repeating it. Keep the file under 60 lines; past that, list the oldest lines under WAITING FOR YOU for the user to prune.
   - No new lesson: leave the file unchanged.
4. **Update your memory** with the same as STATUS, in the project's progress memory file. Update the file; don't add a duplicate.
5. **Commit and push.**
   - Commit on the current feature branch, never on `master`. Write the message to a file and use `git commit -F <file>`.
   - If the session is on a feature branch with an open PR, commit the end-session changes on that branch and push them to the same PR before it is merged. Never push to master; if on master, make a new branch.
   - Ask the user before pushing, unless they already said to push in this session.
6. **Plan sync reminder.** If `DECISIONS.md` changed this session (a commit this session touched it, or it has uncommitted changes), list each new or changed row under WAITING FOR YOU, with: "Send these to the planning chat, then re-export the online plan to `docs/PLAN.online.md`."
7. **Reply with this summary only, a few words per line:**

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
