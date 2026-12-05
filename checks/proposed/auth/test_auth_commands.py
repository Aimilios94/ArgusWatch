"""Week 2, MVP item 4: the two commands run on the PC (docs/plans/week2-fences.md, answer 12).

Contract: `backend.app.safety.auth.enrol.main(service, ask, say) -> int` and
`backend.app.safety.auth.wipe.main(service, ask, say) -> int`. Run for real as
`docker compose exec api python -m backend.app.safety.auth.enrol` (or `.wipe`), they build the service themselves.
Each asks once for a typed confirmation: exactly `ENROL` or `WIPE`. Anything else: exit 1, nothing done, the refusal
logged. `enrol` prints the one-time token alone on its last line. Both are Level 4 for Dot (never run by Dot).
"""

import pytest

from backend.app.safety.auth import AuthError
from backend.app.safety.auth import enrol as enrol_cmd
from backend.app.safety.auth import wipe as wipe_cmd


class Console:
    def __init__(self, answer: str) -> None:
        self.answer = answer
        self.asked = 0
        self.lines: list[str] = []

    def ask(self, prompt: str = "") -> str:
        self.asked += 1
        return self.answer

    def say(self, *args) -> None:
        self.lines.append(" ".join(str(a) for a in args))


def _last(store) -> tuple[str, str]:
    event = store.events()[-1]
    return event["kind"], event["result"]


def test_enrol_prints_a_working_token_after_typed_confirmation(service, store, run):
    console = Console("ENROL")
    assert enrol_cmd.main(service, console.ask, console.say) == 0
    assert console.asked == 1
    assert _last(store) == ("pc_token", "ok")
    token = console.lines[-1].strip()
    run(service.registration_options(token))


@pytest.mark.parametrize("answer", ["", "enrol", "yes", "ENROL ", "WIPE"])
def test_enrol_refuses_without_the_exact_confirmation(service, store, answer):
    console = Console(answer)
    assert enrol_cmd.main(service, console.ask, console.say) == 1
    assert _last(store) == ("pc_token", "refused")
    assert ("pc_token", "ok") not in [(e["kind"], e["result"]) for e in store.events()]


def test_wipe_after_typed_confirmation(service, store, phone, enrolled, login):
    console = Console("WIPE")
    assert wipe_cmd.main(service, console.ask, console.say) == 0
    assert console.asked == 1
    assert ("wipe", "ok") in [(e["kind"], e["result"]) for e in store.events()]
    with pytest.raises(AuthError):
        login(phone)


@pytest.mark.parametrize("answer", ["", "wipe", "yes", "WIPE ", "ENROL"])
def test_wipe_refuses_without_the_exact_confirmation(service, store, phone, enrolled, login, run, answer):
    session = login(phone)
    console = Console(answer)
    assert wipe_cmd.main(service, console.ask, console.say) == 1
    assert _last(store) == ("wipe", "refused")
    assert run(service.session_valid(session)) is True
    login(phone)
