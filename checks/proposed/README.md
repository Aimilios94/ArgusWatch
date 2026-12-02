# checks/proposed/

Tests waiting for the user's approval, one folder per feature (`checks/proposed/<feature>/`).
After approval they move to `checks/locked/` with `git mv`; until then they may change.
