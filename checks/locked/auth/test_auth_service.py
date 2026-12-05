"""Week 2, MVP item 4: passkey login, PC token, recovery codes, re-enrolment, wipe (docs/plans/week2-fences.md).

Plain pytest: in-memory store, software passkeys, a hand-moved clock. The contract is in conftest.py.
`auth_event` kinds: pc_token, register, reenrol, login, logout, fresh, recovery_codes, wipe. `create_pc_token()` logs
("pc_token", "ok"); `registration_options(token)` logs only a refused or locked token, as kind "pc_token".
A fresh check belongs to one session: `fresh_check(session, assertion)`, `require_fresh_auth(session, fresh)`,
`new_recovery_codes(session, fresh)`.
"""

import base64
import json
import os
import re

import pytest

from backend.app.safety.auth import AuthError, LockedOut


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _stored(store) -> str:
    return json.dumps(store.snapshot(), default=str)


def _fresh(service, run, authenticator, session) -> str:
    return run(service.fresh_check(session, authenticator.get(run(service.fresh_options()))))


# --- PC token and first enrolment ------------------------------------------------------------------------------


def test_first_enrolment_needs_a_valid_pc_token(service, phone, run):
    with pytest.raises(AuthError):
        run(service.registration_options("not-a-token"))
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.register("not-a-token", phone.create(options)))


def test_first_enrolment_shows_ten_unique_recovery_codes(enrolled):
    assert len(enrolled) == 10
    assert len(set(enrolled)) == 10
    for code in enrolled:
        assert re.fullmatch(r"[a-z0-9-]{16,}", code), code


def test_first_enrolment_refused_once_a_passkey_exists(service, enrolled, new_authenticator, run):
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.register(token, new_authenticator().create(options)))


def test_pc_token_works_once(service, phone, run):
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    run(service.register(token, phone.create(options)))
    with pytest.raises(AuthError):
        run(service.registration_options(token))


def test_pc_token_expires_after_ten_minutes(service, clock, run):
    token = run(service.create_pc_token())
    clock.advance(seconds=599)
    run(service.registration_options(token))
    clock.advance(seconds=2)
    with pytest.raises(AuthError):
        run(service.registration_options(token))


def test_registration_requires_user_verification(service, phone, run):
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.register(token, phone.create(options, uv=False)))


@pytest.mark.parametrize(
    "kwargs",
    [{"origin": "https://evil.test"}, {"rp_id": "evil.test"}, {"cross_origin": True}],
    ids=["wrong-origin", "wrong-rp-id", "cross-origin"],
)
def test_registration_refuses_a_bad_attestation(service, phone, run, kwargs):
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.register(token, phone.create(options, **kwargs)))


def test_registration_challenge_works_once(service, phone, run):
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.register(token, phone.create(options, uv=False)))
    with pytest.raises(AuthError):
        run(service.register(token, phone.create(options)))
    run(service.register(token, phone.create(run(service.registration_options(token)))))


def test_secrets_are_stored_hashed(service, store, phone, enrolled, login, run):
    session = login(phone)
    token = run(service.create_pc_token())
    fresh = _fresh(service, run, phone, session)
    stored = _stored(store)
    for secret in [session, token, fresh, *enrolled]:
        raw = secret.encode()
        for form in (secret, _b64(raw), base64.b64encode(raw).decode(), raw.hex()):
            assert form not in stored, f"{secret!r} is stored in a reversible form"


# --- Login and sessions ----------------------------------------------------------------------------------------


def test_login_with_a_valid_assertion_gives_a_session(service, phone, enrolled, login, run):
    session = login(phone)
    assert run(service.session_valid(session)) is True


@pytest.mark.parametrize(
    "kwargs",
    [{"origin": "https://evil.test"}, {"rp_id": "evil.test"}, {"uv": False}, {"cross_origin": True}, {"tamper": True}],
    ids=["wrong-origin", "wrong-rp-id", "no-user-verification", "cross-origin", "tampered"],
)
def test_login_refuses_a_bad_assertion(service, phone, enrolled, run, kwargs):
    options = run(service.login_options())
    with pytest.raises(AuthError):
        run(service.login(phone.get(options, **kwargs)))


def test_login_refuses_an_unknown_passkey(service, enrolled, new_authenticator, run):
    options = run(service.login_options())
    with pytest.raises(AuthError):
        run(service.login(new_authenticator().get(options)))


def test_login_refuses_a_challenge_it_never_issued(service, phone, enrolled, run):
    with pytest.raises(AuthError):
        run(service.login(phone.get({"challenge": _b64(os.urandom(32))})))


def test_login_challenge_works_once(service, phone, enrolled, run):
    options = run(service.login_options())
    assertion = phone.get(options)
    run(service.login(assertion))
    with pytest.raises(AuthError):
        run(service.login(assertion))
    with pytest.raises(AuthError):
        run(service.login(phone.get(options)))


def test_registration_challenge_is_not_a_login_challenge(service, phone, enrolled, run):
    token = run(service.create_pc_token())
    reg_options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.login(phone.get(reg_options)))


def test_outstanding_challenges_are_capped(service, store, phone, enrolled, run):
    first = run(service.login_options())
    for _ in range(150):
        last = run(service.login_options())
    assert len(store.snapshot()["challenge"]) <= 100
    with pytest.raises(AuthError):
        run(service.login(phone.get(first)))
    run(service.login(phone.get(last)))


@pytest.mark.parametrize("second", [3, 5], ids=["lower", "equal"])
def test_sign_count_must_go_up(service, phone, enrolled, login, second):
    login(phone, sign_count=5)
    with pytest.raises(AuthError):
        login(phone, sign_count=second)


def test_session_lasts_thirty_days(service, phone, enrolled, login, clock, run):
    session = login(phone)
    clock.advance(days=30, minutes=-1)
    assert run(service.session_valid(session)) is True
    clock.advance(minutes=2)
    assert run(service.session_valid(session)) is False


def test_every_login_gets_a_new_session_id(phone, enrolled, login):
    assert login(phone) != login(phone)


def test_logout_ends_the_session(service, phone, enrolled, login, run):
    session = login(phone)
    run(service.logout(session))
    assert run(service.session_valid(session)) is False


def test_unknown_session_is_not_valid(service, enrolled, run):
    assert run(service.session_valid("not-a-session")) is False


# --- Fresh check -----------------------------------------------------------------------------------------------


def test_fresh_check_works_once(service, phone, enrolled, login, run):
    session = login(phone)
    fresh = _fresh(service, run, phone, session)
    run(service.require_fresh_auth(session, fresh))
    with pytest.raises(AuthError):
        run(service.require_fresh_auth(session, fresh))


def test_fresh_check_expires_after_two_minutes(service, phone, enrolled, login, clock, run):
    session = login(phone)
    fresh = _fresh(service, run, phone, session)
    clock.advance(seconds=121)
    with pytest.raises(AuthError):
        run(service.require_fresh_auth(session, fresh))


def test_fresh_check_needs_the_enrolled_passkey_and_a_session(service, phone, enrolled, login, new_authenticator, run):
    session = login(phone)
    with pytest.raises(AuthError):
        _fresh(service, run, new_authenticator(), session)
    with pytest.raises(AuthError):
        _fresh(service, run, phone, "not-a-session")
    with pytest.raises(AuthError):
        run(service.require_fresh_auth(session, "not-a-fresh-token"))


def test_fresh_check_belongs_to_its_session_and_misuse_burns_it(service, phone, enrolled, login, run):
    session, other = login(phone), login(phone)
    fresh = _fresh(service, run, phone, session)
    with pytest.raises(AuthError):
        run(service.require_fresh_auth(other, fresh))
    with pytest.raises(AuthError):  # shown by another session: treated as stolen, so it is gone
        run(service.require_fresh_auth(session, fresh))


def test_logout_voids_an_outstanding_fresh_check(service, phone, enrolled, login, run):
    session = login(phone)
    fresh = _fresh(service, run, phone, session)
    run(service.logout(session))
    with pytest.raises(AuthError):
        run(service.require_fresh_auth(session, fresh))


# --- Recovery codes and re-enrolment ---------------------------------------------------------------------------


def _reenrol(service, run, authenticator, code, token=None):
    token = token or run(service.create_pc_token())
    options = run(service.registration_options(token))
    run(service.reenrol(token, code, authenticator.create(options)))


def test_reenrolment_swaps_the_passkey_and_revokes_every_session(
    service, phone, enrolled, login, new_authenticator, run
):
    old_session = login(phone)
    fresh = _fresh(service, run, phone, old_session)
    new_phone = new_authenticator()
    _reenrol(service, run, new_phone, enrolled[0])
    assert run(service.session_valid(old_session)) is False
    with pytest.raises(AuthError):
        run(service.require_fresh_auth(old_session, fresh))
    assert run(service.session_valid(login(new_phone))) is True
    with pytest.raises(AuthError):
        login(phone)


def test_recovery_code_works_once(service, enrolled, new_authenticator, run):
    _reenrol(service, run, new_authenticator(), enrolled[0])
    with pytest.raises(AuthError):
        _reenrol(service, run, new_authenticator(), enrolled[0])


def test_reenrolment_refused_with_a_wrong_recovery_code(service, enrolled, new_authenticator, run):
    with pytest.raises(AuthError):
        _reenrol(service, run, new_authenticator(), "not-a-recovery-code")


def test_reenrolment_refused_without_a_good_pc_token(service, enrolled, new_authenticator, clock, run):
    token = run(service.create_pc_token())
    options = run(service.registration_options(token))
    with pytest.raises(AuthError):
        run(service.reenrol("not-a-token", enrolled[0], new_authenticator().create(options)))
    clock.advance(seconds=601)
    with pytest.raises(AuthError):
        run(service.reenrol(token, enrolled[0], new_authenticator().create(options)))


def test_reenrolment_refused_with_a_used_pc_token(service, enrolled, new_authenticator, run):
    token = run(service.create_pc_token())
    _reenrol(service, run, new_authenticator(), enrolled[0], token=token)
    with pytest.raises(AuthError):
        _reenrol(service, run, new_authenticator(), enrolled[1], token=token)


def test_new_recovery_codes_need_a_fresh_check_and_void_the_old_set(
    service, phone, enrolled, login, new_authenticator, run
):
    session = login(phone)
    with pytest.raises(AuthError):
        run(service.new_recovery_codes(session, "not-a-fresh-token"))
    codes = run(service.new_recovery_codes(session, _fresh(service, run, phone, session)))
    assert len(codes) == 10 and not set(codes) & set(enrolled)
    with pytest.raises(AuthError):
        _reenrol(service, run, new_authenticator(), enrolled[0])
    _reenrol(service, run, new_authenticator(), codes[0])


# --- Lockout ---------------------------------------------------------------------------------------------------


def test_five_failed_logins_lock_login_for_fifteen_minutes(service, phone, enrolled, new_authenticator, login, clock):
    stranger = new_authenticator()
    for _ in range(5):
        with pytest.raises(AuthError):
            login(stranger)
    with pytest.raises(LockedOut):
        login(phone)
    clock.advance(minutes=15, seconds=1)
    login(phone)


def test_failures_outside_the_window_do_not_lock(phone, enrolled, new_authenticator, login, clock):
    stranger = new_authenticator()
    for _ in range(4):
        with pytest.raises(AuthError):
            login(stranger)
    clock.advance(minutes=16)
    for _ in range(4):
        with pytest.raises(AuthError):
            login(stranger)
    login(phone)


def test_five_wrong_recovery_codes_lock_recovery(service, enrolled, new_authenticator, run):
    for _ in range(5):
        with pytest.raises(AuthError):
            _reenrol(service, run, new_authenticator(), "not-a-recovery-code")
    with pytest.raises(LockedOut):
        _reenrol(service, run, new_authenticator(), enrolled[0])


def test_five_wrong_pc_tokens_lock_the_pc_token(service, run):
    token = run(service.create_pc_token())
    for _ in range(5):
        with pytest.raises(AuthError):
            run(service.registration_options("not-a-token"))
    with pytest.raises(LockedOut):
        run(service.registration_options(token))


# --- Audit -----------------------------------------------------------------------------------------------------


def test_every_attempt_lands_in_auth_event(service, phone, enrolled, new_authenticator, login, events, run):
    before = len(events())
    with pytest.raises(AuthError):
        login(new_authenticator())
    session = login(phone)
    _fresh(service, run, phone, session)
    run(service.logout(session))
    with pytest.raises(AuthError):
        _reenrol(service, run, new_authenticator(), "not-a-recovery-code")
    assert events()[before:] == [
        ("login", "refused"),
        ("login", "ok"),
        ("fresh", "ok"),
        ("logout", "ok"),
        ("pc_token", "ok"),
        ("reenrol", "refused"),
    ]


def test_a_lockout_is_logged_as_locked(phone, enrolled, new_authenticator, login, events):
    stranger = new_authenticator()
    for _ in range(5):
        with pytest.raises(AuthError):
            login(stranger)
    with pytest.raises(LockedOut):
        login(phone)
    assert events()[-1] == ("login", "locked")


# --- Wipe ------------------------------------------------------------------------------------------------------


def test_wipe_leaves_nothing_and_allows_a_first_enrolment(
    service, phone, enrolled, login, new_authenticator, events, run
):
    session = login(phone)
    run(service.wipe())
    assert run(service.session_valid(session)) is False
    with pytest.raises(AuthError):
        login(phone)
    with pytest.raises(AuthError):
        _reenrol(service, run, new_authenticator(), enrolled[0])
    assert events()[-1] == ("reenrol", "refused")
    new_phone = new_authenticator()
    token = run(service.create_pc_token())
    codes = run(service.register(token, new_phone.create(run(service.registration_options(token)))))
    assert len(codes) == 10
    assert run(service.session_valid(login(new_phone))) is True
    assert ("wipe", "ok") in events()
