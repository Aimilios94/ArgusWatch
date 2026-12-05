"""Week 2, MVP item 4: the same login flow against real Postgres (`-m integration`).

Runs inside the `api` container (added in PR (d)), against a throwaway database named in
`ARGUS_TEST_DATABASE_URL` (asyncpg URL). The name must end in `_test`, so this never touches the real login.
Contract: `backend.app.db.migrate.upgrade(url)` runs the Alembic migrations; `PgAuthStore(url)` is the Postgres store
(`events()` is async in both stores).
"""

import asyncio
import os

import pytest

pytestmark = pytest.mark.integration


@pytest.fixture
def db_url() -> str:
    url = os.environ.get("ARGUS_TEST_DATABASE_URL", "")
    assert url, "set ARGUS_TEST_DATABASE_URL to a throwaway database"
    assert url.rsplit("/", 1)[-1].split("?")[0].endswith("_test"), "the test database name must end in _test"
    return url


def test_login_flow_on_postgres(db_url, config, clock, new_authenticator):
    from backend.app.db.migrate import upgrade

    from backend.app.safety.auth import AuthError, AuthService, PgAuthStore

    upgrade(db_url)

    async def flow():
        store = PgAuthStore(db_url)
        service = AuthService(store, config, clock)
        await service.wipe()
        phone = new_authenticator()
        token = await service.create_pc_token()
        codes = await service.register(token, phone.create(await service.registration_options(token)))
        assert len(codes) == 10
        session = await service.login(phone.get(await service.login_options()))
        assert await service.session_valid(session) is True
        fresh = await service.fresh_check(session, phone.get(await service.fresh_options()))
        await service.require_fresh_auth(session, fresh)
        with pytest.raises(AuthError):
            await service.require_fresh_auth(session, fresh)
        clock.advance(days=30, minutes=1)
        assert await service.session_valid(session) is False
        new_phone = new_authenticator()
        token = await service.create_pc_token()
        await service.reenrol(token, codes[0], new_phone.create(await service.registration_options(token)))
        with pytest.raises(AuthError):
            await service.login(phone.get(await service.login_options()))
        with pytest.raises(AuthError):
            token = await service.create_pc_token()
            await service.reenrol(token, codes[0], new_phone.create(await service.registration_options(token)))
        kinds = [(e["kind"], e["result"]) for e in await store.events()]
        assert ("register", "ok") in kinds and ("reenrol", "refused") in kinds
        await service.wipe()

    asyncio.run(flow())
