"""MVP item 2, against the running worker container: `uv run pytest -m integration`.

Needs `docker compose up -d` first. Recreates the worker once (logins must survive it).
Reads only the existence and size of .env files, never their content.
"""

import json
import secrets
import subprocess
import time
import tomllib
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

ROOT = Path(__file__).resolve().parents[3]
PROJECTS = ROOT.parent
REPO = "/projects/ArgusWatch"
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]
ALLOWED_MCP = {"arguswatch"}  # only the app's own MCP server (none until week 2)


def run(args: list[str], timeout: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def sh(script: str) -> subprocess.CompletedProcess:
    return run([*COMPOSE, "exec", "-T", "worker", "sh", "-c", script])


def ok(script: str) -> str:
    r = sh(script)
    assert r.returncode == 0, f"exit {r.returncode}: {r.stderr.strip()[-300:]}"
    return r.stdout.strip()


def health() -> str:
    cid = run([*COMPOSE, "ps", "-q", "worker"]).stdout.strip()
    if not cid:
        return ""
    r = run(["docker", "inspect", "-f", "{{.State.Health.Status}}", cid])
    return r.stdout.strip()


def wait_healthy(seconds: int = 120) -> None:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if health() == "healthy":
            return
        time.sleep(2)
    pytest.fail(f"worker not healthy after {seconds}s")


@pytest.fixture(scope="module", autouse=True)
def worker_up():
    assert run([*COMPOSE, "ps", "-q", "worker"]).stdout.strip(), "worker is not running; `docker compose up -d`"
    wait_healthy()


def inspect() -> dict:
    cid = run([*COMPOSE, "ps", "-q", "worker"]).stdout.strip()
    return json.loads(run(["docker", "inspect", cid]).stdout)[0]


def test_runs_as_non_root():
    assert ok("id -u") != "0"


def test_projects_are_visible_and_writable():
    assert ok(f"test -d {REPO}/.git && echo yes") == "yes"
    probe = f"{REPO}/runs/.worker-write-probe-{secrets.token_hex(4)}"
    ok(f"mkdir -p {REPO}/runs && touch {probe} && rm {probe}")


def test_repo_env_is_empty_and_read_only():
    assert ok(f"wc -c < {REPO}/.env") == "0"
    assert sh(f"echo x > {REPO}/.env").returncode != 0


def test_every_repo_env_under_projects_is_hidden():
    # Host side: only checks which repos have a .env (never opens it).
    repos = sorted(p.parent.name for p in PROJECTS.glob("*/.env") if p.is_file())
    leaking = [name for name in repos if ok(f"wc -c < '/projects/{name}/.env' 2>/dev/null || echo 0") != "0"]
    assert not leaking, f"these repos' .env files are visible in the worker: {leaking}"


def test_locked_checks_are_read_only():
    r = sh(f"touch {REPO}/checks/locked/.write-probe")
    assert r.returncode != 0 and "Read-only" in r.stderr


def test_no_docker_socket_or_host_drives():
    assert ok("test -e /var/run/docker.sock && echo yes || echo no") == "no"
    assert ok("test -e /mnt/c && echo yes || echo no") == "no"


def test_limits_six_cpus_eight_gib():
    # Docker's own view of the running container, not cgroup files (their layout varies by host).
    host_config = inspect()["HostConfig"]
    assert host_config.get("Memory") == 8 * 1024**3, "memory limit must be 8 GiB"
    nano_cpus = host_config.get("NanoCpus") or 0
    quota, period = host_config.get("CpuQuota") or 0, host_config.get("CpuPeriod") or 0
    cpus = nano_cpus / 1e9 if nano_cpus else (quota / period if period else 0)
    assert cpus == 6, f"CPU limit is {cpus}, expected 6"


HOME = "/home/agent"
LOGIN_DIRS = [f"{HOME}/.claude", f"{HOME}/.vibe"]  # agy's folder joins once it is known


def test_home_is_tmpfs_and_login_folders_are_on_cli_auth():
    info = inspect()
    tmpfs = set(info["HostConfig"].get("Tmpfs") or {}) | {
        m["Destination"] for m in info["Mounts"] if m["Type"] == "tmpfs"
    }
    assert HOME in tmpfs, f"{HOME} must be a tmpfs"
    by_dest = {m["Destination"]: m for m in info["Mounts"]}
    for target in LOGIN_DIRS:
        m = by_dest.get(target)
        assert m and m["Type"] == "volume" and m["Name"].endswith("cli-auth"), f"{target} must be on cli-auth"


def test_login_folders_survive_recreating_the_container():
    token = secrets.token_hex(8)
    for d in LOGIN_DIRS:
        ok(f"echo {token} > {d}/.persist-probe")
    assert run([*COMPOSE, "up", "-d", "--force-recreate", "worker"], timeout=300).returncode == 0
    wait_healthy()
    try:
        for d in LOGIN_DIRS:
            assert ok(f"cat {d}/.persist-probe") == token, f"{d} lost its content"
    finally:
        for d in LOGIN_DIRS:
            sh(f"rm -f {d}/.persist-probe")


def test_rest_of_home_is_wiped_by_a_restart():
    # A plain restart keeps a container's own files; the tmpfs home must not.
    ok(f"echo leftover > {HOME}/.leftover-probe")
    assert run([*COMPOSE, "restart", "worker"], timeout=300).returncode == 0
    wait_healthy()
    assert ok(f"test -e {HOME}/.leftover-probe && echo yes || echo no") == "no", "home kept a file across a restart"


@pytest.mark.parametrize("cli", ["claude", "vibe", "agy"])
def test_cli_is_installed(cli):
    assert ok(f"{cli} --version")


# The settings files may hold tokens (MCP headers, account data). Only server names and
# booleans are kept in locals, so a failing assert never prints file content.


def claude_mcp_names() -> set[str]:
    names = set(json.loads(ok("cat ~/.claude/settings.json")).get("mcpServers") or {})
    # claude's state file sits in home, or inside ~/.claude when CLAUDE_CONFIG_DIR points there.
    for path in ("~/.claude.json", "~/.claude/.claude.json"):
        state = json.loads(ok(f"cat {path} 2>/dev/null || echo {{}}") or "{}")
        names |= set(state.get("mcpServers") or {})
        for project in (state.get("projects") or {}).values():
            names |= set(project.get("mcpServers") or {})
    return names


def vibe_settings() -> tuple[set[str], bool]:
    config = tomllib.loads(ok("cat ~/.vibe/config.toml"))
    names = {str(s.get("name")) for s in config.get("mcp_servers") or []}
    return names, config.get("enable_connectors") is False


def test_claude_settings_have_only_the_apps_mcp_server():
    extra = sorted(claude_mcp_names() - ALLOWED_MCP)
    assert not extra, f"unexpected MCP servers for claude: {extra}"


def test_vibe_config_has_only_the_apps_mcp_server():
    names, connectors_off = vibe_settings()
    extra = sorted(names - ALLOWED_MCP)
    assert not extra, f"unexpected MCP servers for vibe: {extra}"
    assert connectors_off, "Mistral connectors must be off (enable_connectors = false)"


def test_no_personal_github_login():
    assert ok("test -e ~/.config/gh/hosts.yml && echo yes || echo no") == "no"
