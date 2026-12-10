"""PR (d) d5, MVP item 7: the `api` service, its image and the `api-test` service (plan row "stack", always).

Static checks on docker-compose.yml, backend/Dockerfile, .dockerignore and .env.example; no Docker needed and
never reads .env. The `api` service: no host ports, `unless-stopped`, a health check, built from
`backend/Dockerfile` (target `api`), the same `/projects` mount, `.env` masks and read-only `checks/locked/` as
the worker, secrets only as `${NAME:?}`. The image: built from an allowlist (`.dockerignore`), no EXPOSE, no
secret in an ARG or ENV. `api-test` runs only under the `test` profile, with `checks/` read-only and no `/projects`.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILE = ROOT / "docker-compose.yml"
DOCKERFILE = ROOT / "backend" / "Dockerfile"
DOCKERIGNORE = ROOT / ".dockerignore"
ENV_EXAMPLE = ROOT / ".env.example"
ASSIGN_RE = re.compile(r"^([A-Z][A-Z0-9_]*)=(.*)$")
ALLOWLIST = {"backend/", "pyproject.toml", "uv.lock", "MAP.md", "AGENTS.md"}


def secret_names() -> set[str]:
    names = set()
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        m = ASSIGN_RE.match(line.strip())
        if m and "not secret" not in m.group(2).partition("#")[2].lower():
            names.add(m.group(1))
    return names


@pytest.fixture(scope="module")
def services() -> dict:
    return yaml.safe_load(COMPOSE_FILE.read_text(encoding="utf-8"))["services"]


def mounts(svc: dict) -> list:
    """Volumes as comparable values (short syntax strings stay strings)."""
    return [v if isinstance(v, str) else dict(v) for v in svc.get("volumes") or []]


def projects_mounts(svc: dict) -> list:
    return [v for v in mounts(svc) if isinstance(v, str) and ":/projects" in v]


def environment(svc: dict) -> dict[str, str]:
    env = svc.get("environment") or {}
    if isinstance(env, list):
        env = dict(item.split("=", 1) if "=" in item else (item, "") for item in env)
    return {k: "" if v is None else str(v) for k, v in env.items()}


def test_api_publishes_no_port_and_restarts_unless_stopped(services):
    api = services["api"]
    assert not api.get("ports") and not api.get("expose")
    assert api.get("restart") == "unless-stopped"
    assert (api.get("healthcheck") or {}).get("test")
    assert "/health" in " ".join(api["healthcheck"]["test"])


def test_api_is_built_from_the_backend_dockerfile(services):
    build = services["api"]["build"]
    assert build["context"] == "." and build["dockerfile"] == "backend/Dockerfile" and build["target"] == "api"


def test_api_has_the_workers_projects_mounts(services):
    worker, api = projects_mounts(services["worker"]), projects_mounts(services["api"])
    assert worker, "the worker lost its /projects mounts"
    assert api == worker
    assert "..:/projects" in api, "the checkout's parent folder (C:\\Projects) is mounted at /projects"
    assert any(v.endswith("/.env:ro") for v in api), "each repo .env is masked read-only"
    assert any(v.endswith("/checks/locked:ro") for v in api), "checks/locked is read-only"


def test_api_and_api_test_take_secrets_only_as_required_references(services):
    secrets = secret_names()
    for name in ("api", "api-test"):
        for key, value in environment(services[name]).items():
            if key in secrets:
                assert re.fullmatch(rf"\$\{{{key}:?\?[^}}]*\}}", value), f"{name}.{key}"
    assert "MCP_TOKEN_SECRET" in secrets
    assert environment(services["api"])["MCP_TOKEN_SECRET"].startswith("${MCP_TOKEN_SECRET:?")


def test_api_gets_no_token_it_does_not_use(services):
    env = environment(services["api"])
    for unused in ("AGENTS_GITHUB_TOKEN", "OPENROUTER_API_KEY", "GITHUB_MCP_TOKEN", "SESSION_SECRET"):
        assert unused not in env


def test_api_test_runs_only_under_its_profile(services):
    test = services["api-test"]
    assert test.get("profiles") == ["test"]
    assert test["build"]["target"] == "test" and test["build"]["dockerfile"] == "backend/Dockerfile"
    assert not test.get("ports")
    assert mounts(test) == ["./checks:/app/checks:ro"]
    env = environment(test)
    assert env["ARGUS_TEST_DATABASE_URL"].endswith("@postgres:5432/argus_test")
    assert env["ARGUS_TEST_REDIS_URL"].endswith("@redis:6379/15")
    assert "integration" in test["command"]
    for check in (
        "checks/locked/auth/test_auth_pg.py",
        "checks/proposed/runs/test_pg_run_store.py",
        "checks/proposed/queue/test_repo_lock_redis.py",
    ):
        assert check in test["command"], check
    for name, svc in services.items():
        if name != "api-test":
            assert not svc.get("profiles"), f"{name} must start with `docker compose up -d`"


def test_dockerignore_is_an_allowlist():
    lines = [
        line.strip()
        for line in DOCKERIGNORE.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert lines[0] == "*", "everything is left out first"
    let_in = {line[1:] for line in lines if line.startswith("!")}
    assert let_in == ALLOWLIST
    assert not any(".env" in line for line in let_in)
    assert "**/__pycache__" in lines, "bytecode caches stay out of the image"


def test_dockerfile_exposes_nothing_and_holds_no_secret():
    text = DOCKERFILE.read_text(encoding="utf-8")
    instructions = [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]
    assert not any(line.upper().startswith("EXPOSE") for line in instructions)
    secrets = secret_names()
    for line in instructions:
        if line.upper().startswith(("ARG", "ENV")):
            assert not any(name in line for name in secrets), line
    assert ".env" not in "\n".join(line for line in instructions if line.upper().startswith(("COPY", "ADD")))
    stages = re.findall(r"^FROM\s+\S+\s+AS\s+(\S+)", text, re.MULTILINE | re.IGNORECASE)
    assert stages[-1] == "api", "the last stage is the service image"
    api_stage = text.split("AS api", 1)[1]
    assert re.search(r"^USER\s+agent\s*$", api_stage, re.MULTILINE), "the api runs as agent"
    cmd = next(line for line in api_stage.splitlines() if line.startswith("CMD"))
    migrate_then_serve = (
        r"python -m backend\.app\.db\.migrate && exec uvicorn --factory backend\.app\.main:app_from_env"
    )
    assert re.search(migrate_then_serve, cmd), "migrations run before the app starts"
