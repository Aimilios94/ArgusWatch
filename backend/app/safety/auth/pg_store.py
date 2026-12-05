"""The Postgres login store: the same methods as `MemoryAuthStore`, on the tables in `backend/app/db/tables.py`.

Each method runs in its own transaction. Single-use rows (PC token, recovery code, challenge, fresh token) are
used up by one atomic UPDATE or DELETE ... RETURNING, so two requests can't both use the same one.
"""

import datetime as dt

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from backend.app.db.tables import (
    auth_challenge,
    auth_event,
    auth_failure,
    auth_lock,
    auth_session,
    fresh_token,
    passkey,
    pc_token,
    recovery_code,
)

PASSKEY_FIELDS = ("credential_id", "public_key", "sign_count", "transports", "label", "created", "last_used")
# Held until the transaction ends; every passkey write takes it, so they run one at a time.
PASSKEY_LOCK = sa.select(sa.func.pg_advisory_xact_lock(0x41524755))  # "ARGU"


class PgAuthStore:
    def __init__(self, url: str | URL) -> None:
        # NullPool: the PC commands and checks each run their own event loop (asyncio.run).
        self._engine = create_async_engine(url, poolclass=NullPool)

    async def close(self) -> None:
        await self._engine.dispose()

    async def _one(self, stmt) -> dict | None:
        async with self._engine.begin() as conn:
            row = (await conn.execute(stmt)).mappings().first()
        return dict(row) if row else None

    async def _run(self, *stmts) -> None:
        async with self._engine.begin() as conn:
            for stmt in stmts:
                await conn.execute(stmt)

    # --- for checks ---
    async def events(self) -> list[dict]:
        stmt = sa.select(auth_event.c.kind, auth_event.c.result, auth_event.c.at, auth_event.c.detail).order_by(
            auth_event.c.id
        )
        async with self._engine.connect() as conn:
            return [dict(r) for r in (await conn.execute(stmt)).mappings()]

    # --- audit ---
    async def add_event(self, kind: str, result: str, at: dt.datetime, detail: str = "") -> None:
        await self._run(sa.insert(auth_event).values(kind=kind, result=result, at=at, detail=detail))

    # --- PC tokens ---
    async def put_pc_token(self, token_hash: str, expires: dt.datetime) -> None:
        await self._run(sa.insert(pc_token).values(token_hash=token_hash, expires=expires, used_at=None))

    async def get_pc_token(self, token_hash: str) -> dict | None:
        return await self._one(
            sa.select(pc_token.c.expires, pc_token.c.used_at).where(pc_token.c.token_hash == token_hash)
        )

    async def use_pc_token(self, token_hash: str, at: dt.datetime) -> bool:
        stmt = (
            sa.update(pc_token)
            .where(pc_token.c.token_hash == token_hash, pc_token.c.used_at.is_(None))
            .values(used_at=at)
            .returning(pc_token.c.token_hash)
        )
        return await self._one(stmt) is not None

    # --- challenges ---
    async def put_challenge(
        self, challenge: str, purpose: str, expires: dt.datetime, now: dt.datetime, limit: int
    ) -> None:
        """Drops expired challenges, then the oldest, so at most `limit` are outstanding."""
        newest = sa.select(auth_challenge.c.id).order_by(auth_challenge.c.id.desc()).limit(limit)
        await self._run(
            sa.delete(auth_challenge).where(auth_challenge.c.expires <= now),
            sa.insert(auth_challenge).values(challenge=challenge, purpose=purpose, expires=expires),
            sa.delete(auth_challenge).where(auth_challenge.c.id.not_in(newest.scalar_subquery())),
        )

    async def take_challenge(self, challenge: str, purpose: str, now: dt.datetime) -> bool:
        stmt = (
            sa.delete(auth_challenge)
            .where(auth_challenge.c.challenge == challenge, auth_challenge.c.purpose == purpose)
            .returning(auth_challenge.c.expires)
        )
        row = await self._one(stmt)
        return row is not None and row["expires"] > now

    # --- passkeys ---
    async def list_passkeys(self) -> list[dict]:
        async with self._engine.connect() as conn:
            rows = (await conn.execute(sa.select(passkey).order_by(passkey.c.created))).mappings()
            return [dict(r) for r in rows]

    async def get_passkey(self, credential_id: str) -> dict | None:
        return await self._one(sa.select(passkey).where(passkey.c.credential_id == credential_id))

    async def add_first_passkey(self, new: dict) -> bool:
        """Adds the passkey only if none exists; the advisory lock makes two racing first enrolments queue."""
        async with self._engine.begin() as conn:
            await conn.execute(PASSKEY_LOCK)
            if (await conn.execute(sa.select(passkey.c.credential_id).limit(1))).first() is not None:
                return False
            await conn.execute(sa.insert(passkey).values({k: new[k] for k in PASSKEY_FIELDS}))
            return True

    async def replace_passkeys(self, new: dict) -> None:
        await self._run(
            PASSKEY_LOCK, sa.delete(passkey), sa.insert(passkey).values({k: new[k] for k in PASSKEY_FIELDS})
        )

    async def update_sign_count(self, credential_id: str, sign_count: int, at: dt.datetime) -> None:
        await self._run(
            sa.update(passkey)
            .where(passkey.c.credential_id == credential_id)
            .values(sign_count=sign_count, last_used=at)
        )

    # --- sessions ---
    async def add_session(self, session_hash: str, created: dt.datetime, expires: dt.datetime) -> None:
        await self._run(sa.insert(auth_session).values(session_hash=session_hash, created=created, expires=expires))

    async def get_session(self, session_hash: str) -> dict | None:
        return await self._one(
            sa.select(auth_session.c.created, auth_session.c.expires).where(auth_session.c.session_hash == session_hash)
        )

    async def delete_session(self, session_hash: str) -> None:
        await self._run(
            sa.delete(auth_session).where(auth_session.c.session_hash == session_hash),
            sa.delete(fresh_token).where(fresh_token.c.session_hash == session_hash),
        )

    async def delete_all_sessions(self) -> None:
        await self._run(sa.delete(auth_session), sa.delete(fresh_token))

    # --- recovery codes ---
    async def replace_recovery_codes(self, code_hashes: list[str]) -> None:
        stmts = [sa.delete(recovery_code)]
        if code_hashes:
            stmts.append(sa.insert(recovery_code).values([{"code_hash": h, "used_at": None} for h in code_hashes]))
        await self._run(*stmts)

    async def has_recovery_code(self, code_hash: str) -> bool:
        stmt = sa.select(recovery_code.c.code_hash).where(
            recovery_code.c.code_hash == code_hash, recovery_code.c.used_at.is_(None)
        )
        return await self._one(stmt) is not None

    async def use_recovery_code(self, code_hash: str, at: dt.datetime) -> bool:
        stmt = (
            sa.update(recovery_code)
            .where(recovery_code.c.code_hash == code_hash, recovery_code.c.used_at.is_(None))
            .values(used_at=at)
            .returning(recovery_code.c.code_hash)
        )
        return await self._one(stmt) is not None

    # --- fresh checks ---
    async def put_fresh(self, fresh_hash: str, session_hash: str, expires: dt.datetime) -> None:
        await self._run(
            sa.insert(fresh_token).values(fresh_hash=fresh_hash, session_hash=session_hash, expires=expires)
        )

    async def take_fresh(self, fresh_hash: str) -> dict | None:
        stmt = (
            sa.delete(fresh_token)
            .where(fresh_token.c.fresh_hash == fresh_hash)
            .returning(fresh_token.c.session_hash.label("session"), fresh_token.c.expires)
        )
        return await self._one(stmt)

    # --- failures and lockouts ---
    async def add_failure(self, path: str, at: dt.datetime) -> None:
        await self._run(sa.insert(auth_failure).values(path=path, at=at))

    async def count_failures(self, path: str, since: dt.datetime) -> int:
        stmt = sa.select(sa.func.count()).where(auth_failure.c.path == path, auth_failure.c.at > since)
        async with self._engine.connect() as conn:
            return int((await conn.execute(stmt)).scalar_one())

    async def clear_failures(self, path: str) -> None:
        await self._run(sa.delete(auth_failure).where(auth_failure.c.path == path))

    async def set_lock(self, path: str, until: dt.datetime) -> None:
        stmt = insert(auth_lock).values(path=path, until=until)
        await self._run(stmt.on_conflict_do_update(index_elements=[auth_lock.c.path], set_={"until": until}))

    async def get_lock(self, path: str) -> dt.datetime | None:
        row = await self._one(sa.select(auth_lock.c.until).where(auth_lock.c.path == path))
        return row["until"] if row else None

    # --- wipe (the audit log stays) ---
    async def wipe(self) -> None:
        await self._run(
            *(
                sa.delete(t)
                for t in (
                    pc_token,
                    auth_challenge,
                    passkey,
                    auth_session,
                    recovery_code,
                    fresh_token,
                    auth_failure,
                    auth_lock,
                )
            )
        )
