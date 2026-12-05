"""PC-only command, last resort: delete every passkey, session and recovery code.

Run on the PC when the phone and every recovery code are lost:
`docker compose exec api python -m backend.app.safety.auth.wipe`, then `... auth.enrol` for a fresh first passkey.
Level 4 for Dot (never). Asks for the typed confirmation `WIPE`; anything else does nothing. Logged to `auth_event`.
"""

import asyncio
import sys
from collections.abc import Callable

CONFIRM = "WIPE"


def main(service=None, ask: Callable[[str], str] = input, say: Callable[..., None] = print) -> int:
    if service is None:
        from .factory import service_from_env

        service = service_from_env()
    answer = ask(f"Type {CONFIRM} to delete every passkey, session and recovery code: ")
    if answer != CONFIRM:
        asyncio.run(service.record("wipe", "refused", "wipe command not confirmed"))
        say("Not confirmed; nothing done.")
        return 1
    asyncio.run(service.wipe())
    say("Wiped. Run the enrol command to set up a new passkey.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
