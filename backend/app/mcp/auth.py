"""Issue run bearers and authorize requests against current run state."""

from collections.abc import Callable
from dataclasses import dataclass

from fastmcp.server.auth.auth import AccessToken
from fastmcp.server.auth.providers.jwt import JWTVerifier
from fastmcp.server.dependencies import get_access_token
from joserfc import jwt
from joserfc.jwk import OctKey

from backend.app.runs.folders import ID_RE
from backend.app.runs.store import RunAccessStore

from .limits import MIN_TOKEN_SECRET_BYTES

ROLES = ("orchestrator", "coder", "reviewer", "researcher")


@dataclass(frozen=True)
class RunClaims:
    role: str
    run_id: str
    expires_at: int

    def __post_init__(self):
        if self.role not in ROLES or not isinstance(self.run_id, str) or not ID_RE.fullmatch(self.run_id):
            raise ValueError("Invalid run identity.")
        if type(self.expires_at) is not int:
            raise ValueError("Invalid run expiry.")


def _check_secret(secret: bytes) -> None:
    if not isinstance(secret, bytes) or len(secret) < MIN_TOKEN_SECRET_BYTES:
        raise ValueError("MCP_TOKEN_SECRET requires at least 32 bytes.")


def mint_run_token(*, role: str, run_id: str, expires_at: int, secret: bytes) -> str:
    _check_secret(secret)
    claims = RunClaims(role, run_id, expires_at)
    return jwt.encode(
        {"alg": "HS256"},
        {"role": claims.role, "run_id": claims.run_id, "exp": claims.expires_at},
        OctKey.import_key(secret),
        algorithms=["HS256"],
    )


def _token_claims(token: AccessToken | None) -> RunClaims | None:
    if token is None:
        return None
    try:
        values = token.claims
        return RunClaims(values["role"], values["run_id"], values["exp"])
    except (KeyError, TypeError, ValueError):
        return None


def verified_claims() -> RunClaims | None:
    """Read the identity accepted by the transport before per-operation authorization."""
    return _token_claims(get_access_token())


class RunVerifier(JWTVerifier):
    def __init__(self, secret: bytes, store: RunAccessStore, clock: Callable[[], int]):
        _check_secret(secret)
        super().__init__(public_key=secret, algorithm="HS256")
        self.store = store
        self.clock = clock

    async def _identity(self, token: AccessToken | None, *, active: bool) -> RunClaims | None:
        try:
            claims = _token_claims(token)
            if claims is None:
                return None
            row = await self.store.get_run_access(claims.run_id)
            if row is None or row.deadline.utcoffset() is None:
                return None
            if not self.clock() < claims.expires_at <= row.deadline.timestamp():
                return None
            if active and (row.role != claims.role or row.status != "running" or row.ended is not None):
                return None
            return claims
        except Exception:  # noqa: BLE001 - store errors must deny access
            # Missing claims, invalid store rows and lookup failures all deny access.
            return None

    async def load_access_token(self, token: str) -> AccessToken | None:
        verified = await super().load_access_token(token)
        return verified if await self._identity(verified, active=False) else None

    async def current_run(self) -> RunClaims | None:
        return await self._identity(get_access_token(), active=True)
