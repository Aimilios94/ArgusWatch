"""The login store: the async interface the service uses, and the in-memory version for plain pytest.

Every secret (session id, PC token, recovery code, fresh token) reaches the store only as a SHA-256 hash.
`PgAuthStore` (pg_store.py) is the Postgres version with the same methods.
"""

import copy
import datetime as dt
from typing import Any, Protocol


class AuthStore(Protocol):
    async def add_event(self, kind: str, result: str, at: dt.datetime, detail: str = "") -> None: ...

    async def put_pc_token(self, token_hash: str, expires: dt.datetime) -> None: ...
    async def get_pc_token(self, token_hash: str) -> dict | None: ...
    async def use_pc_token(self, token_hash: str, at: dt.datetime) -> bool: ...

    async def put_challenge(
        self, challenge: str, purpose: str, expires: dt.datetime, now: dt.datetime, limit: int
    ) -> None: ...
    async def take_challenge(self, challenge: str, purpose: str, now: dt.datetime) -> bool: ...

    async def list_passkeys(self) -> list[dict]: ...
    async def get_passkey(self, credential_id: str) -> dict | None: ...
    async def add_first_passkey(self, passkey: dict) -> bool: ...
    async def replace_passkeys(self, passkey: dict) -> None: ...
    async def update_sign_count(self, credential_id: str, sign_count: int, at: dt.datetime) -> None: ...

    async def add_session(self, session_hash: str, created: dt.datetime, expires: dt.datetime) -> None: ...
    async def get_session(self, session_hash: str) -> dict | None: ...
    async def delete_session(self, session_hash: str) -> None: ...
    async def delete_all_sessions(self) -> None: ...

    async def replace_recovery_codes(self, code_hashes: list[str]) -> None: ...
    async def has_recovery_code(self, code_hash: str) -> bool: ...
    async def use_recovery_code(self, code_hash: str, at: dt.datetime) -> bool: ...

    async def put_fresh(self, fresh_hash: str, session_hash: str, expires: dt.datetime) -> None: ...
    async def take_fresh(self, fresh_hash: str) -> dict | None: ...

    async def add_failure(self, path: str, at: dt.datetime) -> None: ...
    async def count_failures(self, path: str, since: dt.datetime) -> int: ...
    async def clear_failures(self, path: str) -> None: ...
    async def set_lock(self, path: str, until: dt.datetime) -> None: ...
    async def get_lock(self, path: str) -> dt.datetime | None: ...

    async def wipe(self) -> None: ...


class MemoryAuthStore:
    """In-memory store; `snapshot()` and `events()` let checks look at everything it holds."""

    def __init__(self) -> None:
        self._t: dict[str, Any] = {
            "auth_event": [],
            "pc_token": {},
            "challenge": {},
            "passkey": {},
            "auth_session": {},
            "recovery_code": {},
            "fresh": {},
            "failure": [],
            "lock": {},
        }

    # --- for checks ---
    def snapshot(self) -> dict:
        return copy.deepcopy(self._t)

    async def events(self) -> list[dict]:
        return copy.deepcopy(self._t["auth_event"])

    # --- audit ---
    async def add_event(self, kind: str, result: str, at: dt.datetime, detail: str = "") -> None:
        self._t["auth_event"].append({"kind": kind, "result": result, "at": at, "detail": detail})

    # --- PC tokens ---
    async def put_pc_token(self, token_hash: str, expires: dt.datetime) -> None:
        self._t["pc_token"][token_hash] = {"expires": expires, "used_at": None}

    async def get_pc_token(self, token_hash: str) -> dict | None:
        row = self._t["pc_token"].get(token_hash)
        return dict(row) if row else None

    async def use_pc_token(self, token_hash: str, at: dt.datetime) -> bool:
        row = self._t["pc_token"].get(token_hash)
        if not row or row["used_at"] is not None:
            return False
        row["used_at"] = at
        return True

    # --- challenges ---
    async def put_challenge(
        self, challenge: str, purpose: str, expires: dt.datetime, now: dt.datetime, limit: int
    ) -> None:
        """Drops expired challenges, then the oldest, so at most `limit` are outstanding."""
        live = {k: v for k, v in self._t["challenge"].items() if v["expires"] > now}
        live[challenge] = {"purpose": purpose, "expires": expires}
        self._t["challenge"] = dict(list(live.items())[-limit:])

    async def take_challenge(self, challenge: str, purpose: str, now: dt.datetime) -> bool:
        row = self._t["challenge"].get(challenge)
        if not row or row["purpose"] != purpose:
            return False
        del self._t["challenge"][challenge]
        return row["expires"] > now

    # --- passkeys ---
    async def list_passkeys(self) -> list[dict]:
        return [dict(r) for r in self._t["passkey"].values()]

    async def get_passkey(self, credential_id: str) -> dict | None:
        row = self._t["passkey"].get(credential_id)
        return dict(row) if row else None

    async def add_first_passkey(self, passkey: dict) -> bool:
        """Adds the passkey only if none exists yet (no await in between, so it is atomic here)."""
        if self._t["passkey"]:
            return False
        self._t["passkey"] = {passkey["credential_id"]: dict(passkey)}
        return True

    async def replace_passkeys(self, passkey: dict) -> None:
        self._t["passkey"] = {passkey["credential_id"]: dict(passkey)}

    async def update_sign_count(self, credential_id: str, sign_count: int, at: dt.datetime) -> None:
        row = self._t["passkey"][credential_id]
        row["sign_count"] = sign_count
        row["last_used"] = at

    # --- sessions ---
    async def add_session(self, session_hash: str, created: dt.datetime, expires: dt.datetime) -> None:
        self._t["auth_session"][session_hash] = {"created": created, "expires": expires}

    async def get_session(self, session_hash: str) -> dict | None:
        row = self._t["auth_session"].get(session_hash)
        return dict(row) if row else None

    async def delete_session(self, session_hash: str) -> None:
        self._t["auth_session"].pop(session_hash, None)
        self._t["fresh"] = {k: v for k, v in self._t["fresh"].items() if v["session"] != session_hash}

    async def delete_all_sessions(self) -> None:
        self._t["auth_session"] = {}
        self._t["fresh"] = {}

    # --- recovery codes ---
    async def replace_recovery_codes(self, code_hashes: list[str]) -> None:
        self._t["recovery_code"] = {h: {"used_at": None} for h in code_hashes}

    async def has_recovery_code(self, code_hash: str) -> bool:
        row = self._t["recovery_code"].get(code_hash)
        return bool(row) and row["used_at"] is None

    async def use_recovery_code(self, code_hash: str, at: dt.datetime) -> bool:
        row = self._t["recovery_code"].get(code_hash)
        if not row or row["used_at"] is not None:
            return False
        row["used_at"] = at
        return True

    # --- fresh checks ---
    async def put_fresh(self, fresh_hash: str, session_hash: str, expires: dt.datetime) -> None:
        self._t["fresh"][fresh_hash] = {"session": session_hash, "expires": expires}

    async def take_fresh(self, fresh_hash: str) -> dict | None:
        return self._t["fresh"].pop(fresh_hash, None)

    # --- failures and lockouts ---
    async def add_failure(self, path: str, at: dt.datetime) -> None:
        self._t["failure"].append({"path": path, "at": at})

    async def count_failures(self, path: str, since: dt.datetime) -> int:
        return sum(1 for f in self._t["failure"] if f["path"] == path and f["at"] > since)

    async def clear_failures(self, path: str) -> None:
        self._t["failure"] = [f for f in self._t["failure"] if f["path"] != path]

    async def set_lock(self, path: str, until: dt.datetime) -> None:
        self._t["lock"][path] = until

    async def get_lock(self, path: str) -> dt.datetime | None:
        return self._t["lock"].get(path)

    # --- wipe ---
    async def wipe(self) -> None:
        for name in ("pc_token", "challenge", "passkey", "auth_session", "recovery_code", "fresh", "lock"):
            self._t[name] = {}
        self._t["failure"] = []
