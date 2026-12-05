"""Passkey login (MVP item 4). See service.py; the PC commands are enrol.py and wipe.py."""

from .config import AuthConfig
from .service import AuthError, AuthService, LockedOut
from .store import AuthStore, MemoryAuthStore

__all__ = ["AuthConfig", "AuthError", "AuthService", "AuthStore", "LockedOut", "MemoryAuthStore", "PgAuthStore"]


def __getattr__(name: str):
    if name == "PgAuthStore":  # imported on first use, so plain checks don't load the database driver
        from .pg_store import PgAuthStore

        return PgAuthStore
    raise AttributeError(name)
