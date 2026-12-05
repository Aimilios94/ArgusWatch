"""Runs the Alembic migrations: `python -m backend.app.db.migrate` in the `api` container, or `upgrade(url)`.

The URL never goes into Alembic's config (no password in a config value): migrations run on a connection
passed in through `Config.attributes`.
"""

import asyncio
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

MIGRATIONS = Path(__file__).with_name("migrations")


def _run(connection, revision: str) -> None:
    cfg = Config()
    cfg.set_main_option("script_location", MIGRATIONS.as_posix())
    cfg.attributes["connection"] = connection
    command.upgrade(cfg, revision)


async def _upgrade(url: str | URL, revision: str) -> None:
    engine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(_run, revision)
    finally:
        await engine.dispose()


def upgrade(url: str | URL, revision: str = "head") -> None:
    asyncio.run(_upgrade(url, revision))


def main() -> int:
    from .settings import database_url_from_env

    upgrade(database_url_from_env())
    print("Migrations: up to date")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
