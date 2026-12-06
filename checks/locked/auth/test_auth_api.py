"""Week 2, MVP item 4: the login routes and the session cookie (docs/plans/week2-fences.md).

Contract: `backend.app.api.auth.build_router(service)` returns a FastAPI router with
POST /auth/login/options, POST /auth/login (body: the assertion), POST /auth/logout and GET /auth/session;
the session lives only in the cookie `COOKIE_NAME` ("argus_session"). Refused → 401, locked out → 429.
"""

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.app.api.auth import COOKIE_NAME, build_router


@pytest.fixture
def client(service, enrolled):
    app = FastAPI()
    app.include_router(build_router(service))
    return TestClient(app, base_url="https://arguswatch.test")


def _login(client, authenticator, **kwargs):
    options = client.post("/auth/login/options").json()
    return client.post("/auth/login", json=authenticator.get(options, **kwargs))


def test_cookie_name():
    assert COOKIE_NAME == "argus_session"


def test_login_sets_a_strict_thirty_day_cookie(client, phone):
    response = _login(client, phone)
    assert response.status_code == 200
    header = response.headers["set-cookie"]
    parts = [p.strip().lower() for p in header.split(";")]
    assert parts[0].startswith(f"{COOKIE_NAME}=")
    assert "httponly" in parts
    assert "secure" in parts
    assert "samesite=strict" in parts
    assert "max-age=2592000" in parts
    assert "path=/" in parts
    value = parts[0].split("=", 1)[1]
    assert value and value not in response.text


def test_session_route_needs_the_cookie(client, phone):
    assert client.get("/auth/session").status_code == 401
    _login(client, phone)
    assert client.get("/auth/session").status_code == 200


def test_logout_ends_the_session_and_clears_the_cookie(client, phone):
    _login(client, phone)
    response = client.post("/auth/logout")
    assert response.status_code == 200
    assert COOKIE_NAME not in client.cookies
    assert client.get("/auth/session").status_code == 401


def test_a_forged_cookie_is_refused(client, phone):
    _login(client, phone)
    real = client.cookies[COOKIE_NAME]
    client.cookies.clear()
    # Sent as a raw header, so the test doesn't depend on the client's cookie jar: httpx2 (Starlette's
    # TestClient since fastmcp, 5 Dec) keeps a domain-less cookie beside the login's and sends the real one.
    assert client.get("/auth/session", headers={"cookie": f"{COOKIE_NAME}={real}"}).status_code == 200
    assert client.get("/auth/session", headers={"cookie": f"{COOKIE_NAME}=forged-session-value"}).status_code == 401


def test_a_stolen_cookie_is_useless_after_logout(client, phone):
    _login(client, phone)
    stolen = client.cookies[COOKIE_NAME]
    client.post("/auth/logout")
    client.cookies.set(COOKIE_NAME, stolen)
    assert client.get("/auth/session").status_code == 401


def test_refused_login_is_401_without_a_cookie(client, new_authenticator):
    response = _login(client, new_authenticator())
    assert response.status_code == 401
    assert "set-cookie" not in response.headers


def test_lockout_is_429(client, phone, new_authenticator):
    stranger = new_authenticator()
    for _ in range(5):
        assert _login(client, stranger).status_code == 401
    response = _login(client, phone)
    assert response.status_code == 429
    assert "set-cookie" not in response.headers
