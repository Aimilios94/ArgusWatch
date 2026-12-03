"""MVP item 1: Docker Compose, secrets, Postgres + pgvector, Redis with persistence.

Static checks on docker-compose.yml and .env.example. No Docker needed, so these run
in `uv run pytest` and in CI. They never read .env.
"""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
COMPOSE_FILE = ROOT / "docker-compose.yml"
ENV_EXAMPLE = ROOT / ".env.example"
CORE_SERVICES = {"postgres", "redis", "worker"}
ASSIGN_RE = re.compile(r"^([A-Z][A-Z0-9_]*)=(.*)$")
# ${NAME...} or $NAME as Compose interpolates them; $$NAME is left to the container's shell.
VAR_REF_RE = re.compile(r"(?<!\$)\$(?:\{([A-Za-z_][A-Za-z0-9_]*)|([A-Za-z_][A-Za-z0-9_]*))")
YAML_COMMENT_RE = re.compile(r"(?:^|\s)#.*$", re.MULTILINE)


def env_example() -> dict[str, str]:
    """NAME -> comment, from .env.example."""
    names = {}
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        m = ASSIGN_RE.match(line.strip())
        if m:
            names[m.group(1)] = m.group(2).partition("#")[2].strip()
    return names


def secret_names() -> set[str]:
    return {name for name, comment in env_example().items() if "not secret" not in comment.lower()}


@pytest.fixture(scope="module")
def compose() -> dict:
    assert COMPOSE_FILE.is_file(), "docker-compose.yml is missing at the repo root"
    return yaml.safe_load(COMPOSE_FILE.read_text(encoding="utf-8"))


def service(compose: dict, name: str) -> dict:
    return compose["services"][name]


def environment(svc: dict) -> dict[str, str]:
    env = svc.get("environment") or {}
    if isinstance(env, list):
        env = dict(item.split("=", 1) if "=" in item else (item, "") for item in env)
    return {k: "" if v is None else str(v) for k, v in env.items()}


def command_text(svc: dict) -> str:
    cmd = svc.get("command") or ""
    return " ".join(cmd) if isinstance(cmd, list) else str(cmd)


def volume_targets(svc: dict) -> dict[str, str]:
    """target -> source, for short and long volume syntax."""
    out = {}
    for v in svc.get("volumes") or []:
        if isinstance(v, dict):
            out[v["target"]] = str(v.get("source", ""))
        else:
            m = re.match(r"^((?:[A-Za-z]:)?[^:]+):([^:]+)(?::[^:]+)?$", v)
            assert m, f"cannot parse volume {v!r}"
            out[m.group(2)] = m.group(1)
    return out


def test_project_name_and_core_services(compose):
    assert compose.get("name") == "arguswatch"
    assert CORE_SERVICES <= set(compose["services"]), f"missing: {CORE_SERVICES - set(compose['services'])}"


def test_every_service_restarts_unless_stopped(compose):
    # unless-stopped, not always: a container stopped by the kill switch must stay stopped.
    wrong = {n: s.get("restart") for n, s in compose["services"].items() if s.get("restart") != "unless-stopped"}
    assert not wrong, f"restart must be unless-stopped: {wrong}"


def test_every_service_has_a_healthcheck(compose):
    missing = [n for n, s in compose["services"].items() if not (s.get("healthcheck") or {}).get("test")]
    assert not missing, f"no healthcheck: {missing}"


@pytest.mark.parametrize("name", ["postgres", "redis"])
def test_images_are_pinned(compose, name):
    image = service(compose, name).get("image", "")
    assert ":" in image, f"{name}: image has no tag"
    tag = image.rsplit(":", 1)[1]
    assert tag != "latest" and re.search(r"\d", tag), f"{name}: pin an exact version, got {image!r}"


def test_postgres_is_pgvector_on_17(compose):
    image = service(compose, "postgres").get("image", "")
    assert image.startswith("pgvector/pgvector:") and "pg17" in image, image


def test_pgvector_extension_created_at_init(compose):
    targets = volume_targets(service(compose, "postgres"))
    assert "/docker-entrypoint-initdb.d" in targets, "mount docker/postgres/init at /docker-entrypoint-initdb.d"
    sql = " ".join(p.read_text(encoding="utf-8").lower() for p in (ROOT / "docker" / "postgres" / "init").glob("*.sql"))
    assert re.search(r"create\s+extension\s+if\s+not\s+exists\s+vector", sql)


def test_redis_persists_and_needs_a_password(compose):
    cmd = command_text(service(compose, "redis"))
    assert re.search(r"--appendonly\s+yes", cmd), "Redis needs --appendonly yes"
    assert "--requirepass" in cmd, "Redis needs --requirepass"
    assert "REDIS_PASSWORD" in cmd, "the password comes from REDIS_PASSWORD, never a literal"


@pytest.mark.parametrize(("name", "target"), [("postgres", "/var/lib/postgresql/data"), ("redis", "/data")])
def test_data_lives_on_named_volumes(compose, name, target):
    source = volume_targets(service(compose, name)).get(target)
    assert source, f"{name}: nothing mounted at {target}"
    assert source in (compose.get("volumes") or {}), f"{name}: {target} must be a named volume, got {source!r}"


@pytest.mark.parametrize("name", ["postgres", "redis"])
def test_database_and_queue_publish_no_ports(compose, name):
    assert not service(compose, name).get("ports"), f"{name} must not publish ports to the host"


def test_no_service_loads_the_env_file_whole(compose):
    # Each service gets only the variables it names; env_file would hand it every secret.
    offenders = [n for n, s in compose["services"].items() if s.get("env_file")]
    assert not offenders, f"use explicit environment: entries, not env_file: {offenders}"


def test_secrets_are_only_variable_references(compose):
    secrets = secret_names()
    bad = []
    for n, s in compose["services"].items():
        for key, value in environment(s).items():
            # ${NAME:?msg} or ${NAME?msg}: Compose stops if the secret is unset, never a default.
            if key in secrets and not re.fullmatch(rf"\$\{{{key}:?\?[^}}]*\}}", value):
                bad.append(f"{n}.{key}")
    assert not bad, f"secrets must be written as ${{NAME:?}}: {bad}"


def test_build_time_token_is_not_in_compose():
    # GITHUB_MCP_TOKEN is the builder's own token; no service, build arg or command may use it.
    assert "GITHUB_MCP_TOKEN" not in COMPOSE_FILE.read_text(encoding="utf-8")


def test_every_compose_variable_is_in_env_example():
    text = YAML_COMMENT_RE.sub("", COMPOSE_FILE.read_text(encoding="utf-8"))
    used = {a or b for a, b in VAR_REF_RE.findall(text)}
    missing = used - set(env_example())
    assert not missing, f"add these names to .env.example: {sorted(missing)}"


def test_env_example_holds_names_only():
    with_values = []
    for line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        m = ASSIGN_RE.match(line.strip())
        if m and m.group(2).partition("#")[0].strip():
            with_values.append(m.group(1))
    assert not with_values, f".env.example must not hold values: {with_values}"


def test_env_is_git_ignored():
    # Reads .gitignore rather than asking git: the nightly review runs tests in a copy without .git.
    lines = {line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
    assert lines & {".env", "/.env"}, ".env must be listed in .gitignore"
