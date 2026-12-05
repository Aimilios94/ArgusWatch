"""Builds the real login service from the environment (inside the `api` container)."""

import datetime as dt

from .config import AuthConfig
from .service import AuthService


def service_from_env() -> AuthService:
    from backend.app.db.settings import database_url_from_env

    from .pg_store import PgAuthStore

    return AuthService(PgAuthStore(database_url_from_env()), AuthConfig.from_env(), lambda: dt.datetime.now(dt.UTC))
