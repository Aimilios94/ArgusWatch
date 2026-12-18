# Session-state PR 1: parked (owner decision, 18 Dec 2026)

Decision: park PR 1. No more fix rounds and no one-move closeout design. `feat/session-state` stays at 59bc41a and
`feat/locked-test-check` at 79cca53, both local only; nothing is pushed, promoted or deleted from them. Reason: the
closing and relay counting parts are dropped from the scope; a tiny session-ID PR replaces PR 1 (built fresh from
`github/master`). Review date for every item below: 2026-12-24.

## The 9 Astra findings on 59bc41a (all dropped with the closing and relay-count scope)

| # | Sev. | Finding | Normal use |
|---|---|---|---|
| 1 | High | A fresh draft is deleted as a retry (same session ID restarted after its own close) | rare, yes |
| 2 | High | An old dated closeout can be overwritten (more than 64 sessions later, or corrupt file plus same-ID restart) | no |
| 3 | High | A retry can leave two dated files (failed replace, date change, directory-read error) | no |
| 4 | High | A delayed relay counts against another builder; a delayed `start` replaces the active one | yes; late-start part kept in the tiny PR |
| 5 | Med | A padded `session_id` fills the size cap and `close` fails | no |
| 6 | Med | A bogus dated file such as `closed/2026-02-31-A.json` crashes every close | no |
| 7 | Med | A writer outside the lock between the dated save and the final replace is lost | no |
| 8 | Med | `/start-session` registers the builder before the owner's OK | yes; kept in the tiny PR (register only after the OK) |
| 9 | Low | `close` follows a symlinked lock file for one stat call, then refuses | no |

Mutation survivor R038 (`scripts/session_state.py:222`, `temporary.unlink(missing_ok=True)` to `False`): probably a
real small gap (cleanup could mask the original error); dropped with the archive-copy code.

## Record and measure

Astra findings and fix rounds per PR go in `docs/learning/fix-rounds.md` (this PR: 3 rounds plus 2 corrective runs,
Astra FAIL 8, then 9). The 5-day workflow review compares them for the next PRs; revert the brief-template rule
(`docs/plans/brief_template.md`) if they do not drop after two reviews.
