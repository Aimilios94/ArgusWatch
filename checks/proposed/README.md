# checks/proposed/

Tests waiting for the user's approval, one folder per feature (`checks/proposed/<feature>/`).
After approval they move to `checks/locked/` with `git mv`; until then they may change.
A new version of a locked test goes here at the same path; after the user's OK it replaces
the locked one with `git mv -f checks/proposed/<f> checks/locked/<f>`.
In a build worktree, the same two moves run on its branch as
`git -C C:/Worktrees/<name> mv [-f] checks/proposed/<f> checks/locked/<f>`, after the user's own OK
in the session naming the file (a relayed OK does not count).
Every move takes one file, never a folder. If the target subfolder of `checks/locked/` is new, it is
made first with `mkdir checks/locked/<name>` (in a worktree: `mkdir C:/Worktrees/<wt>/checks/locked/<name>`),
the only folder the guard hook lets the builder create there.
