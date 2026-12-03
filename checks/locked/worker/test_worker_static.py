"""MVP item 2: the worker container, static checks on docker-compose.yml and its Dockerfile."""

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
PROJECTS = ROOT.parent  # C:\Projects, mounted as /projects
REPO_IN_CONTAINER = "/projects/ArgusWatch"  # fixed: the nightly review runs tests in a temp copy
EIGHT_GIB = 8 * 1024**3
UNIT = {"": 1, "b": 1, "k": 1024, "m": 1024**2, "g": 1024**3}


@pytest.fixture(scope="module")
def worker() -> dict:
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    return compose["services"]["worker"]


def mounts(svc: dict) -> list[dict]:
    """[{source, target, read_only, type}] for short and long volume syntax; tmpfs entries left out."""
    out = []
    for v in svc.get("volumes") or []:
        if isinstance(v, dict) and v.get("type") == "tmpfs":
            continue
        if isinstance(v, dict):
            out.append(
                {
                    "source": str(v.get("source", "")),
                    "target": v["target"],
                    "read_only": bool(v.get("read_only")),
                    "type": v.get("type", ""),
                }
            )
            continue
        m = re.match(r"^((?:[A-Za-z]:)?[^:]+):([^:]+)(?::([^:]+))?$", v)
        assert m, f"cannot parse volume {v!r}"
        src, dst, mode = m.groups()
        is_bind = src.startswith((".", "/", "~", "$")) or re.match(r"^[A-Za-z]:", src)
        out.append(
            {
                "source": src,
                "target": dst,
                "read_only": "ro" in (mode or "").split(","),
                "type": "bind" if is_bind else "volume",
            }
        )
    return out


def by_target(svc: dict) -> dict[str, dict]:
    return {m["target"]: m for m in mounts(svc)}


def host_path(source: str) -> Path:
    return (ROOT / source).resolve() if not re.match(r"^[A-Za-z]:|^/", source) else Path(source).resolve()


def test_worker_builds_from_docker_worker(worker):
    build = worker.get("build")
    context = build if isinstance(build, str) else (build or {}).get("context", "")
    assert host_path(context) == (ROOT / "docker" / "worker").resolve()
    assert (ROOT / "docker" / "worker" / "Dockerfile").is_file()


def test_projects_folder_is_mounted_read_write(worker):
    m = by_target(worker).get("/projects")
    assert m, "mount C:\\Projects at /projects"
    assert host_path(m["source"]) == PROJECTS.resolve()
    assert not m["read_only"], "/projects is read-write (the self-building milestone needs it)"


def test_env_file_is_hidden_by_an_empty_read_only_file(worker):
    m = by_target(worker).get(f"{REPO_IN_CONTAINER}/.env")
    assert m, f"mask {REPO_IN_CONTAINER}/.env with an empty file"
    assert m["read_only"], "the mask must be read-only"
    mask = host_path(m["source"])
    assert mask.is_file() and mask.stat().st_size == 0, f"{mask} must exist and be empty"
    assert mask.name != ".env"


def test_locked_checks_are_read_only(worker):
    m = by_target(worker).get(f"{REPO_IN_CONTAINER}/checks/locked")
    assert m, "mount checks/locked again, read-only"
    assert m["read_only"]
    assert host_path(m["source"]) == (ROOT / "checks" / "locked").resolve()


HOME = "/home/agent"
LOGIN_DIRS = [f"{HOME}/.claude", f"{HOME}/.vibe"]  # agy's folder joins once it is known


def home_is_tmpfs(svc: dict) -> bool:
    tmpfs = svc.get("tmpfs") or []
    entries = [tmpfs] if isinstance(tmpfs, str) else list(tmpfs)
    if any(str(e).split(":", 1)[0] == HOME for e in entries):
        return True
    return any(
        isinstance(v, dict) and v.get("type") == "tmpfs" and v.get("target") == HOME for v in svc.get("volumes") or []
    )


def test_home_is_fresh_on_every_start(worker):
    # Home is a tmpfs: anything an agent leaves there is gone after a restart.
    assert home_is_tmpfs(worker), f"mount {HOME} as tmpfs"
    assert HOME not in by_target(worker), f"nothing but the tmpfs may be mounted at {HOME}"


@pytest.mark.parametrize("target", LOGIN_DIRS)
def test_login_folders_live_on_the_cli_auth_volume(worker, target):
    m = by_target(worker).get(target)
    assert m and m["type"] == "volume" and m["source"] == "cli-auth", f"mount the cli-auth volume at {target}"


def test_cli_auth_holds_only_login_folders(worker):
    # Only ~/.<cli> folders come from cli-auth, and nothing else under home persists.
    for m in mounts(worker):
        if m["target"].startswith(f"{HOME}/"):
            assert m["source"] == "cli-auth", f"{m['target']}: only cli-auth may persist under {HOME}"
        if m["source"] == "cli-auth":
            assert re.fullmatch(rf"{HOME}/\.[\w.-]+", m["target"]), f"cli-auth mounted at {m['target']}"


def test_host_paths_stay_inside_the_projects_folder(worker):
    # No home folder, no ~/.claude, ~/.vibe, ~/.ssh, gh login, and no Docker socket.
    for m in mounts(worker):
        if m["type"] != "bind":
            continue
        assert "docker.sock" not in m["source"], "never mount the Docker socket"
        path = host_path(m["source"])
        assert path == PROJECTS.resolve() or PROJECTS.resolve() in path.parents, f"{m['source']} is outside {PROJECTS}"


def test_limits_six_cpus_eight_gib(worker):
    limits = ((worker.get("deploy") or {}).get("resources") or {}).get("limits") or {}
    assert float(limits.get("cpus", 0)) == 6
    mem = re.fullmatch(r"(\d+)\s*([bkmg]?)i?b?", str(limits.get("memory", "")).lower())
    assert mem and int(mem.group(1)) * UNIT[mem.group(2)] == EIGHT_GIB, f"memory limit {limits.get('memory')!r}"


def test_no_extra_privileges(worker):
    assert not worker.get("privileged")
    assert not worker.get("cap_add")
    assert not worker.get("devices")
    assert worker.get("network_mode") not in ("host",)
    assert worker.get("pid") != "host"
    assert not worker.get("ports"), "the worker publishes no ports"


def test_runs_as_a_non_root_user(worker):
    user = str(worker.get("user", "")).split(":")[0]
    if not user:
        dockerfile = (ROOT / "docker" / "worker" / "Dockerfile").read_text(encoding="utf-8")
        users = re.findall(r"^\s*USER\s+(\S+)", dockerfile, re.MULTILINE)
        user = users[-1].split(":")[0] if users else "root"
    assert user not in ("root", "0"), "the worker must not run as root"


def test_build_time_token_never_reaches_the_worker(worker):
    assert not worker.get("env_file")
    env = worker.get("environment") or {}
    names = {e.split("=", 1)[0] for e in env} if isinstance(env, list) else set(env)
    assert "GITHUB_MCP_TOKEN" not in names
