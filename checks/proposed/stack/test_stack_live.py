"""MVP item 1, against the running stack: `uv run pytest -m integration`.

Needs `docker compose up -d` first. Commands that need a password run inside the
container and read it from the container's own environment, so no value ever reaches
this test or its output. Restarts postgres and redis once each.
"""

import json
import secrets
import subprocess
import time
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]
PSQL = 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc'
REDIS = 'REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli --no-auth-warning'


def run(args: list[str], timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def sh(svc: str, script: str) -> subprocess.CompletedProcess:
    return run([*COMPOSE, "exec", "-T", svc, "sh", "-c", script])


def ok(svc: str, script: str) -> str:
    r = sh(svc, script)
    assert r.returncode == 0, f"{svc}: exit {r.returncode}: {r.stderr.strip()[-300:]}"
    return r.stdout.strip()


def ps() -> dict[str, dict]:
    r = run([*COMPOSE, "ps", "--all", "--format", "json"])
    assert r.returncode == 0, r.stderr
    text = r.stdout.strip()
    rows = json.loads(text) if text.startswith("[") else [json.loads(x) for x in text.splitlines() if x]
    return {row["Service"]: row for row in rows}


def wait_healthy(svc: str, seconds: int = 120) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if ps().get(svc, {}).get("Health") == "healthy":
            return
        time.sleep(2)
    pytest.fail(f"{svc} not healthy after {seconds}s")


@pytest.fixture(scope="module", autouse=True)
def stack_up():
    rows = ps()
    for svc in ("postgres", "redis", "worker"):
        assert svc in rows, f"{svc} is not running; start the stack with `docker compose up -d`"
        wait_healthy(svc)


def inspect(svc: str) -> dict:
    cid = run([*COMPOSE, "ps", "-q", svc]).stdout.strip()
    return json.loads(run(["docker", "inspect", cid]).stdout)[0]


@pytest.mark.parametrize("svc", ["postgres", "redis", "worker"])
def test_service_restart_policy(svc):
    assert inspect(svc)["HostConfig"]["RestartPolicy"]["Name"] == "unless-stopped"


@pytest.mark.parametrize("svc", ["postgres", "redis"])
def test_no_ports_on_the_host(svc):
    published = [p for p in ps()[svc].get("Publishers") or [] if p.get("PublishedPort")]
    assert not published, f"{svc} publishes {published}"


def test_pgvector_extension_is_installed():
    assert ok("postgres", f"{PSQL} \"select extname from pg_extension where extname = 'vector'\"") == "vector"


def test_postgres_data_survives_a_restart():
    token = secrets.token_hex(8)
    ok(
        "postgres",
        f"{PSQL} \"create table if not exists _persist_check (v text); insert into _persist_check values ('{token}')\"",
    )
    assert run([*COMPOSE, "restart", "postgres"]).returncode == 0
    wait_healthy("postgres")
    try:
        assert token in ok("postgres", f'{PSQL} "select v from _persist_check"')
    finally:
        ok("postgres", f'{PSQL} "drop table if exists _persist_check"')


def test_redis_refuses_clients_without_the_password():
    r = sh("redis", "redis-cli ping")
    assert "NOAUTH" in r.stdout + r.stderr


def test_redis_append_only_is_on():
    assert ok("redis", f"{REDIS} config get appendonly").splitlines()[-1] == "yes"


def test_redis_data_survives_a_restart():
    token = secrets.token_hex(8)
    ok("redis", f"{REDIS} set _persist_check {token}")
    assert run([*COMPOSE, "restart", "redis"]).returncode == 0
    wait_healthy("redis")
    try:
        assert ok("redis", f"{REDIS} get _persist_check") == token
    finally:
        ok("redis", f"{REDIS} del _persist_check")
