# Independent check of the session state work, final head (defensive, read-only on source and tests)

This is a defensive check of the repository's own tooling. Branch `feat/session-state`; the head is the clone's
current HEAD (report it). Base `github/master`. You did not write it. The work changes the command sources the
builder runs (`/start-session`, `/end-session`) and the scripts they call. The launcher locked-test check is NOT in
this branch any more (it lives on another branch); ignore it.

## What to do

1. Work only on a temporary copy outside the repo tree; `git status --short` in the clone ends empty.
2. Read `git diff github/master HEAD`. The design: `runs/session/current.json` is the only authoritative file. It holds
   the session identity, state, relay counts and up to 64 closed session IDs. A builder close writes a dated closeout
   named `<date>-<session-id>.json`, then atomically replaces `current.json` (the commit point), then deletes its
   per-session input `runs/session/close-input-<session-id>.json`. One shared reader returns missing, valid or
   unreadable. `start` on an unreadable file copies it to `current.json.corrupt-<time>` and registers fresh (relay counts
   unknown); `close`, `check`, `set` and `relay` refuse on unreadable; `wait` and `clear` edit the task list and warn;
   `show`, `relays` and the vault say "unavailable". A missing file keeps the legacy no-session-ID close working.
3. Look for, each with an exact input and what it could do:
   * a way to close or overwrite another builder's session, closeout or counts (stale builder, shared input file,
     same-ID re-registration, a midnight retry, leftover inputs of other sessions being deleted);
   * a state where the owner is stuck (cannot start, cannot close) or where a corrupt file is lost instead of kept;
   * a crash, partial write or double closeout at any step of close or recovery (replace the file, fail at each step);
   * duplicate JSON keys, oversized files, huge counters or long fields that get past a limit;
   * reads or writes outside `runs/session/`, following a link, or destroying an existing file;
   * anything in the changed command sources or generated copies that widens what an agent may do without the owner.
4. Is any locked refusal flipped? Run the locked launcher, worker, vault and shared-core tests.
5. Already known, do not report: swapping `runs/session` for a link between the path check and the write (owner-accepted
   known limit, review 24 Dec).
6. Earlier findings that must now be fixed, each re-tested with its original input: a stale closeout closing another
   builder; a shared closeout input overwritten by another session; corrupt relay history blocking registration; a
   failed second save leaving a half-applied start; huge counters and long model names; duplicate `session_id` keys;
   re-registering the same ID losing its counts; a corrupt `current.json` letting the legacy close through.
7. Write the four-line summary and `## Usage` block (under 12,000 characters) at the run folder the launcher names,
   `- Mode: normal`, no `## ` heading after Usage. The Result line says plainly **PASS** or **FAIL** with the count.
