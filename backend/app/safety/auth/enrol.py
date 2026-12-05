"""PC-only command: print a one-time enrolment token (first passkey, or re-enrolment with a recovery code).

Run on the PC: `docker compose exec api python -m backend.app.safety.auth.enrol`. Level 4 for Dot (never).
Asks for the typed confirmation `ENROL`; anything else does nothing. Both outcomes go to `auth_event`.
"""

import asyncio
import sys
from collections.abc import Callable

CONFIRM = "ENROL"


def main(service=None, ask: Callable[[str], str] = input, say: Callable[..., None] = print) -> int:
    if service is None:
        from .factory import service_from_env

        service = service_from_env()
    answer = ask(f"Type {CONFIRM} to create a one-time enrolment token (valid 10 minutes): ")
    if answer != CONFIRM:
        asyncio.run(service.record("pc_token", "refused", "enrol command not confirmed"))
        say("Not confirmed; nothing done.")
        return 1
    token = asyncio.run(service.create_pc_token())
    say("One-time enrolment token, valid 10 minutes:")
    say(token)
    return 0


if __name__ == "__main__":
    sys.exit(main())
