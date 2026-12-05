"""Shared fixtures for the week 2 login checks (MVP item 4, docs/plans/week2-fences.md).

The contract these checks pin (backend/app/safety/auth/):
- `AuthConfig(rp_id, rp_name, origin)` with the plan's defaults: 30-day sessions, fresh check 120 s, 10 recovery
  codes, 5 failures in 15 minutes lock a path for 15 minutes, PC token valid 600 s.
- `MemoryAuthStore()`: the in-memory store (Postgres is `PgAuthStore`, checked in `-m integration`).
  `snapshot()` returns everything stored, as plain data; `await events()` (async in every store) returns the
  `auth_event` rows as dicts with at least `kind` and `result` (`ok`, `refused` or `locked`).
- `AuthService(store, config, clock)`, async, every refusal raised as `AuthError` (a lockout as its subclass
  `LockedOut`). Options are dicts with a base64url `challenge`; credentials are the browser's JSON as dicts.
  At most 100 challenges are outstanding at a time (the oldest go first). A fresh check belongs to one session.

`SoftAuthenticator` is a software passkey: a real P-256 key, "none" attestation, user presence and verification
flags, a sign counter. Nothing here talks to a network or a database.
"""

import asyncio
import datetime as dt
import hashlib
import json
import os
import struct

import pytest
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from webauthn.helpers import bytes_to_base64url, encode_cbor

from backend.app.safety.auth import AuthConfig, AuthService, MemoryAuthStore

RP_ID = "arguswatch.test"
ORIGIN = "https://arguswatch.test"

FLAG_UP = 0x01
FLAG_UV = 0x04
FLAG_AT = 0x40


class Clock:
    """A clock the tests move by hand."""

    def __init__(self) -> None:
        self.now = dt.datetime(2026, 1, 15, 12, 0, tzinfo=dt.UTC)

    def __call__(self) -> dt.datetime:
        return self.now

    def advance(self, **kwargs) -> None:
        self.now += dt.timedelta(**kwargs)


class SoftAuthenticator:
    """A software passkey that answers `navigator.credentials.create()` and `.get()` like a browser would."""

    def __init__(self) -> None:
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.cred_id = os.urandom(32)
        self.sign_count = 0

    def _cose_key(self) -> bytes:
        nums = self.key.public_key().public_numbers()
        return encode_cbor({1: 2, 3: -7, -1: 1, -2: nums.x.to_bytes(32, "big"), -3: nums.y.to_bytes(32, "big")})

    @staticmethod
    def _client_data(kind: str, challenge: str, origin: str, cross_origin: bool) -> bytes:
        data = {"type": kind, "challenge": challenge, "origin": origin, "crossOrigin": cross_origin}
        if cross_origin:
            data["topOrigin"] = "https://evil.test"
        return json.dumps(data).encode()

    def create(
        self, options: dict, *, origin: str = ORIGIN, rp_id: str = RP_ID, uv: bool = True, cross_origin: bool = False
    ) -> dict:
        client_data = self._client_data("webauthn.create", options["challenge"], origin, cross_origin)
        flags = FLAG_UP | FLAG_AT | (FLAG_UV if uv else 0)
        auth_data = (
            hashlib.sha256(rp_id.encode()).digest()
            + bytes([flags])
            + struct.pack(">I", self.sign_count)
            + bytes(16)
            + struct.pack(">H", len(self.cred_id))
            + self.cred_id
            + self._cose_key()
        )
        attestation = encode_cbor({"fmt": "none", "attStmt": {}, "authData": auth_data})
        cid = bytes_to_base64url(self.cred_id)
        return {
            "id": cid,
            "rawId": cid,
            "type": "public-key",
            "response": {
                "clientDataJSON": bytes_to_base64url(client_data),
                "attestationObject": bytes_to_base64url(attestation),
            },
        }

    def get(
        self,
        options: dict,
        *,
        origin: str = ORIGIN,
        rp_id: str = RP_ID,
        uv: bool = True,
        sign_count: int | None = None,
        cross_origin: bool = False,
        tamper: bool = False,
    ) -> dict:
        if sign_count is None:
            self.sign_count += 1
            sign_count = self.sign_count
        client_data = self._client_data("webauthn.get", options["challenge"], origin, cross_origin)
        auth_data = (
            hashlib.sha256(rp_id.encode()).digest()
            + bytes([FLAG_UP | (FLAG_UV if uv else 0)])
            + struct.pack(">I", sign_count)
        )
        signature = self.key.sign(auth_data + hashlib.sha256(client_data).digest(), ec.ECDSA(hashes.SHA256()))
        if tamper:  # one flipped bit in the signed data, after signing
            auth_data = auth_data[:-1] + bytes([auth_data[-1] ^ 0x01])
        cid = bytes_to_base64url(self.cred_id)
        return {
            "id": cid,
            "rawId": cid,
            "type": "public-key",
            "response": {
                "clientDataJSON": bytes_to_base64url(client_data),
                "authenticatorData": bytes_to_base64url(auth_data),
                "signature": bytes_to_base64url(signature),
            },
        }


def _run(coro):
    """Run one service call to completion (the service is async; the checks stay plain pytest)."""
    return asyncio.run(coro)


@pytest.fixture
def run():
    return _run


@pytest.fixture
def new_authenticator():
    """Make another software passkey (a new phone, or an attacker's)."""
    return SoftAuthenticator


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def config() -> AuthConfig:
    return AuthConfig(rp_id=RP_ID, rp_name="ArgusWatch test", origin=ORIGIN)


@pytest.fixture
def store() -> MemoryAuthStore:
    return MemoryAuthStore()


@pytest.fixture
def events(store):
    """`events()`: the `auth_event` rows so far, as (kind, result) pairs."""
    return lambda: [(e["kind"], e["result"]) for e in _run(store.events())]


@pytest.fixture
def service(store, config, clock) -> AuthService:
    return AuthService(store, config, clock)


@pytest.fixture
def phone() -> SoftAuthenticator:
    return SoftAuthenticator()


@pytest.fixture
def enrolled(service, phone) -> list[str]:
    """First enrolment done with `phone`; returns the recovery codes it showed once."""
    token = _run(service.create_pc_token())
    options = _run(service.registration_options(token))
    return _run(service.register(token, phone.create(options)))


@pytest.fixture
def login(service):
    """`login(authenticator, **get_kwargs)`: fresh options, an assertion, the session id."""

    def _login(authenticator: SoftAuthenticator, **kwargs) -> str:
        options = _run(service.login_options())
        return _run(service.login(authenticator.get(options, **kwargs)))

    return _login
