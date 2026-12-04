# checks/proposed/

Tests waiting for the user's approval, one folder per feature (`checks/proposed/<feature>/`).
After approval they move to `checks/locked/` with `git mv`; until then they may change.
A new version of a locked test goes here at the same path; after the user's OK it replaces
the locked one with `git mv -f checks/proposed/<f> checks/locked/<f>`.
