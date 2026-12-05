"""Passkey login for the single user (MVP item 4, docs/plans/week2-fences.md).

Being on the PC is proven by a one-time token from a command run there (enrol.py), never by an IP address:
behind `tailscale serve` every request reaches the backend from 127.0.0.1. Every secret is stored as a SHA-256 hash;
every attempt goes to `auth_event`. Failures lock their path (login, recovery, pc_token) after `max_failures` in the
window. All refusals raise `AuthError`; a lockout raises `LockedOut`.
"""

import datetime as dt
import hashlib
import secrets
from collections.abc import Callable

from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import base64url_to_bytes, bytes_to_base64url, options_to_json_dict, parse_client_data_json
from webauthn.helpers.exceptions import WebAuthnException
from webauthn.helpers.structs import (
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from .config import AuthConfig
from .store import AuthStore

USER_ID = b"arguswatch-owner"
USER_NAME = "owner"
RECOVERY_ALPHABET = "abcdefghijklmnopqrstuvwxyz0123456789"
MAX_CHALLENGES = 100
# What malformed or forged browser data raises; each is a refusal, never a crash.
BAD_INPUT = (WebAuthnException, KeyError, TypeError, ValueError, AttributeError)


class AuthError(Exception):
    """Any refused login, enrolment, recovery or fresh check."""


class LockedOut(AuthError):
    """Too many failures on this path; wait for the lockout to end."""


def _hash(secret: str) -> str:
    return hashlib.sha256(secret.strip().encode()).hexdigest()


def _new_recovery_code() -> str:
    groups = ["".join(secrets.choice(RECOVERY_ALPHABET) for _ in range(5)) for _ in range(4)]
    return "-".join(groups)


def _challenge_of(credential: dict) -> str:
    """The challenge the browser signed, as hex; '' for malformed or cross-origin client data."""
    try:
        client_data = parse_client_data_json(base64url_to_bytes(credential["response"]["clientDataJSON"]))
    except BAD_INPUT:
        return ""
    if client_data.cross_origin:  # py_webauthn doesn't check this; an embedding page must never sign us in
        return ""
    return client_data.challenge.hex()


class AuthService:
    def __init__(self, store: AuthStore, config: AuthConfig, clock: Callable[[], dt.datetime]) -> None:
        self.store = store
        self.config = config
        self.clock = clock

    # --- helpers ---
    async def record(self, kind: str, result: str, detail: str = "") -> None:
        """Write one `auth_event` row (also used by the enrol and wipe commands)."""
        await self.store.add_event(kind, result, self.clock(), detail)

    async def _check_lock(self, path: str, kind: str) -> None:
        until = await self.store.get_lock(path)
        if until is not None and self.clock() < until:
            await self.record(kind, "locked", path)
            raise LockedOut(path)

    async def _fail(self, path: str, kind: str, detail: str) -> AuthError:
        now = self.clock()
        await self.store.add_failure(path, now)
        since = now - dt.timedelta(seconds=self.config.failure_window_seconds)
        if await self.store.count_failures(path, since) >= self.config.max_failures:
            await self.store.set_lock(path, now + dt.timedelta(seconds=self.config.lockout_seconds))
            await self.store.clear_failures(path)
        await self.record(kind, "refused", detail)
        return AuthError(detail)

    async def _check_pc_token(self, token: str) -> str:
        await self._check_lock("pc_token", "pc_token")
        token_hash = _hash(token)
        row = await self.store.get_pc_token(token_hash)
        if row is None or row["used_at"] is not None or row["expires"] <= self.clock():
            raise await self._fail("pc_token", "pc_token", "unknown, used or expired PC token")
        return token_hash

    async def _new_challenge(self, purpose: str, challenge: bytes) -> None:
        expires = self.clock() + dt.timedelta(seconds=self.config.challenge_seconds)
        await self.store.put_challenge(challenge.hex(), purpose, expires, self.clock(), MAX_CHALLENGES)

    async def _verify_assertion(self, credential: dict, purpose: str, kind: str) -> None:
        """Checks an assertion for `purpose` (login or fresh); failures count on the login path."""
        await self._check_lock("login", kind)
        challenge = _challenge_of(credential) if isinstance(credential, dict) else ""
        if not challenge or not await self.store.take_challenge(challenge, purpose, self.clock()):
            raise await self._fail("login", kind, "unknown, used or expired challenge")
        passkey = await self.store.get_passkey(str(credential.get("id", "")))
        if passkey is None:
            raise await self._fail("login", kind, "unknown passkey")
        try:
            verified = verify_authentication_response(
                credential=credential,
                expected_challenge=bytes.fromhex(challenge),
                expected_rp_id=self.config.rp_id,
                expected_origin=self.config.origin,
                credential_public_key=base64url_to_bytes(passkey["public_key"]),
                credential_current_sign_count=passkey["sign_count"],
                require_user_verification=True,
            )
        except BAD_INPUT as exc:
            raise await self._fail("login", kind, f"assertion refused: {type(exc).__name__}") from exc
        await self.store.update_sign_count(passkey["credential_id"], verified.new_sign_count, self.clock())

    async def _verify_registration(self, credential: dict, kind: str) -> dict:
        challenge = _challenge_of(credential) if isinstance(credential, dict) else ""
        if not challenge or not await self.store.take_challenge(challenge, "register", self.clock()):
            await self.record(kind, "refused", "unknown, used or expired challenge")
            raise AuthError("challenge")
        try:
            verified = verify_registration_response(
                credential=credential,
                expected_challenge=bytes.fromhex(challenge),
                expected_rp_id=self.config.rp_id,
                expected_origin=self.config.origin,
                require_user_verification=True,
            )
        except BAD_INPUT as exc:
            await self.record(kind, "refused", f"registration refused: {type(exc).__name__}")
            raise AuthError("registration") from exc
        now = self.clock()
        return {
            "credential_id": bytes_to_base64url(verified.credential_id),
            "public_key": bytes_to_base64url(verified.credential_public_key),
            "sign_count": verified.sign_count,
            "transports": list(credential.get("response", {}).get("transports", []) or []),
            "label": "passkey",
            "created": now,
            "last_used": None,
        }

    async def _issue_recovery_codes(self) -> list[str]:
        codes = [_new_recovery_code() for _ in range(self.config.recovery_code_count)]
        await self.store.replace_recovery_codes([_hash(c) for c in codes])
        return codes

    # --- PC token and enrolment ---
    async def create_pc_token(self) -> str:
        token = secrets.token_urlsafe(24)
        expires = self.clock() + dt.timedelta(seconds=self.config.pc_token_seconds)
        await self.store.put_pc_token(_hash(token), expires)
        await self.record("pc_token", "ok")
        return token

    async def registration_options(self, pc_token: str) -> dict:
        await self._check_pc_token(pc_token)
        existing = await self.store.list_passkeys()
        options = generate_registration_options(
            rp_id=self.config.rp_id,
            rp_name=self.config.rp_name,
            user_name=USER_NAME,
            user_id=USER_ID,
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.PREFERRED,
                user_verification=UserVerificationRequirement.REQUIRED,
            ),
            exclude_credentials=[
                PublicKeyCredentialDescriptor(id=base64url_to_bytes(p["credential_id"])) for p in existing
            ],
        )
        await self._new_challenge("register", options.challenge)
        return options_to_json_dict(options)

    async def register(self, pc_token: str, credential: dict) -> list[str]:
        """First passkey only; returns the recovery codes, shown once."""
        token_hash = await self._check_pc_token(pc_token)
        if await self.store.list_passkeys():
            await self.record("register", "refused", "a passkey already exists")
            raise AuthError("a passkey already exists")
        passkey = await self._verify_registration(credential, "register")
        if not await self.store.use_pc_token(token_hash, self.clock()):
            raise await self._fail("pc_token", "pc_token", "PC token already used")
        if not await self.store.add_first_passkey(passkey):  # atomic: two racing first enrolments, one wins
            await self.record("register", "refused", "a passkey already exists")
            raise AuthError("a passkey already exists")
        codes = await self._issue_recovery_codes()
        await self.record("register", "ok")
        return codes

    async def reenrol(self, pc_token: str, recovery_code: str, credential: dict) -> None:
        """Recovery code + PC token: the new passkey replaces every old one; every session ends."""
        await self._check_lock("recovery", "reenrol")
        token_hash = await self._check_pc_token(pc_token)
        code_hash = _hash(recovery_code.lower())
        if not await self.store.has_recovery_code(code_hash):
            raise await self._fail("recovery", "reenrol", "unknown or used recovery code")
        passkey = await self._verify_registration(credential, "reenrol")
        if not await self.store.use_pc_token(token_hash, self.clock()):
            raise await self._fail("pc_token", "pc_token", "PC token already used")
        if not await self.store.use_recovery_code(code_hash, self.clock()):
            raise await self._fail("recovery", "reenrol", "recovery code already used")
        await self.store.replace_passkeys(passkey)
        await self.store.delete_all_sessions()
        await self.record("reenrol", "ok")

    # --- login and sessions ---
    async def _assertion_options(self, purpose: str) -> dict:
        passkeys = await self.store.list_passkeys()
        options = generate_authentication_options(
            rp_id=self.config.rp_id,
            allow_credentials=[
                PublicKeyCredentialDescriptor(id=base64url_to_bytes(p["credential_id"])) for p in passkeys
            ],
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        await self._new_challenge(purpose, options.challenge)
        return options_to_json_dict(options)

    async def login_options(self) -> dict:
        return await self._assertion_options("login")

    async def login(self, credential: dict) -> str:
        await self._verify_assertion(credential, "login", "login")
        session = secrets.token_urlsafe(32)
        now = self.clock()
        await self.store.add_session(_hash(session), now, now + dt.timedelta(days=self.config.session_days))
        await self.record("login", "ok")
        return session

    async def session_valid(self, session: str) -> bool:
        row = await self.store.get_session(_hash(session))
        return row is not None and row["expires"] > self.clock()

    async def logout(self, session: str) -> None:
        await self.store.delete_session(_hash(session))
        await self.record("logout", "ok")

    # --- fresh check ---
    async def fresh_options(self) -> dict:
        return await self._assertion_options("fresh")

    async def fresh_check(self, session: str, credential: dict) -> str:
        """A fresh passkey check inside a live session; the token it returns belongs to that session."""
        if not await self.session_valid(session):
            await self.record("fresh", "refused", "no session")
            raise AuthError("no session")
        await self._verify_assertion(credential, "fresh", "fresh")
        token = secrets.token_urlsafe(32)
        expires = self.clock() + dt.timedelta(seconds=self.config.fresh_seconds)
        await self.store.put_fresh(_hash(token), _hash(session), expires)
        await self.record("fresh", "ok")
        return token

    async def require_fresh_auth(self, session: str, fresh_token: str) -> None:
        """Accepts a fresh check made in the last `fresh_seconds` in this live session, once."""
        row = await self.store.take_fresh(_hash(fresh_token))
        if row is None or row["expires"] <= self.clock() or row["session"] != _hash(session):
            await self.record("fresh", "refused", "fresh token unknown, expired, used or of another session")
            raise AuthError("no fresh check")
        if not await self.session_valid(session):
            await self.record("fresh", "refused", "no session")
            raise AuthError("no session")

    async def new_recovery_codes(self, session: str, fresh_token: str) -> list[str]:
        try:
            await self.require_fresh_auth(session, fresh_token)
        except AuthError:
            await self.record("recovery_codes", "refused", "no fresh check")
            raise
        codes = await self._issue_recovery_codes()
        await self.record("recovery_codes", "ok")
        return codes

    # --- wipe ---
    async def wipe(self) -> None:
        """Last resort, run only from the PC (wipe.py): no passkey, session or recovery code is left."""
        await self.store.wipe()
        await self.record("wipe", "ok")
