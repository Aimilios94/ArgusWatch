"""Where the app database is, from the environment (inside the `api` container)."""

import os

from sqlalchemy.engine import URL


def database_url_from_env() -> URL:
    """An asyncpg URL from `POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DB` (names in `.env.example`).

    `POSTGRES_HOST` (default `postgres`, the compose service) and `POSTGRES_PORT` (default 5432) are optional.
    """
    return URL.create(
        "postgresql+asyncpg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ.get("POSTGRES_HOST", "postgres"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        database=os.environ["POSTGRES_DB"],
    )
