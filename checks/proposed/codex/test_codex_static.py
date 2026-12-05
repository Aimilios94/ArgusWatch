"""Task 0: the Codex container, static checks on docker-compose.yml and docker/codex/.

Codex runs in its own `codex` service, not the worker (5 Dec 2026): only this container gets a
seccomp profile that lets Codex's sandbox (bubblewrap) create user namespaces, and it sees only
the Codex clone, never C:\\Projects. No Docker needed.
"""

import hashlib
import json
import re
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
CODEX_DIR = ROOT / "docker" / "codex"
CLONE = Path("C:/Worktrees/ArgusWatch-codex")
WS = "/worktrees/codex"
HOME = "/home/agent"
USERNS_SYSCALLS = {"clone", "mount", "pivot_root", "setns", "umount2", "unshare"}
# sha256 of Docker's default profile (moby/profiles a0fa70805f742f7da15b367770d802ea2a86c68b,
# seccomp/default.json) as canonical JSON: the base may not drift from it.
DOCKER_DEFAULT_SHA256 = "8fbd0c8cf3e4bfe63e36a3584d2b5682e3a2aeade5986f1d699577edb4b14a9e"
NEVER_UNCONDITIONAL = {
    "bpf", "kexec_load", "kexec_file_load", "init_module", "finit_module", "delete_module",
    "open_by_handle_at", "reboot", "swapon", "swapoff", "acct", "userfaultfd", "perf_event_open",
    "keyctl", "add_key", "request_key", "mount_setattr", "move_mount", "fsopen", "fsmount",
    "fsconfig", "open_tree", "quotactl", "settimeofday", "clock_settime", "syslog", "iopl",
    "ioperm", "umount", "sethostname", "setdomainname", "chroot",
}  # fmt: skip


@pytest.fixture(scope="module")
def compose() -> dict:
    return yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def codex(compose) -> dict:
    assert "codex" in compose["services"], "add the codex service"
    return compose["services"]["codex"]


def mounts(svc: dict) -> dict[str, dict]:
    """target -> {source, read_only, type, subpath}, for short and long volume syntax."""
    out = {}
    for v in svc.get("volumes") or []:
        if isinstance(v, dict):
            out[v["target"]] = {
                "source": str(v.get("source", "")),
                "read_only": bool(v.get("read_only")),
                "type": v.get("type", ""),
                "subpath": (v.get("volume") or {}).get("subpath", ""),
            }
            continue
        m = re.match(r"^((?:[A-Za-z]:)?[^:]+):([^:]+)(?::([^:]+))?$", v)
        assert m, f"cannot parse volume {v!r}"
        src, dst, mode = m.groups()
        is_bind = src.startswith((".", "/", "~", "$")) or re.match(r"^[A-Za-z]:", src)
        out[dst] = {
            "source": src,
            "read_only": "ro" in (mode or "").split(","),
            "type": "bind" if is_bind else "volume",
            "subpath": "",
        }
    return out


def host_path(source: str) -> Path:
    return Path(source) if re.match(r"^[A-Za-z]:|^/", source) else (ROOT / source).resolve()


def same(a: Path, b: Path) -> bool:
    return a.as_posix().rstrip("/").lower() == b.as_posix().rstrip("/").lower()


# --- the service ----------------------------------------------------------------------


def test_codex_builds_from_docker_codex(codex):
    build = codex.get("build")
    context = build if isinstance(build, str) else (build or {}).get("context", "")
    assert host_path(context) == CODEX_DIR.resolve()
    assert (CODEX_DIR / "Dockerfile").is_file()


def test_these_four_mounts_and_nothing_else(codex):
    expected = {WS, f"{WS}/.env", f"{WS}/checks/locked", f"{HOME}/.codex"}
    assert set(mounts(codex)) == expected, f"unexpected mounts: {sorted(set(mounts(codex)) ^ expected)}"


def test_codex_sees_only_its_clone(codex):
    m = mounts(codex)
    assert "/projects" not in m and not any(t.startswith("/projects/") for t in m), "codex never sees C:\\Projects"
    ws = m.get(WS)
    assert ws and ws["type"] == "bind" and not ws["read_only"], f"mount the clone read-write at {WS}"
    assert same(host_path(ws["source"]), CLONE)
    for target, mount in m.items():
        if mount["type"] != "bind":
            continue
        assert "docker.sock" not in mount["source"], "never mount the Docker socket"
        src = host_path(mount["source"])
        inside_clone = same(src, CLONE) or src.as_posix().lower().startswith(CLONE.as_posix().lower() + "/")
        assert inside_clone or same(src, (ROOT / "docker" / "worker" / "env-mask").resolve()), f"{target}: {src}"


def test_clone_env_is_masked_by_the_empty_file(codex):
    m = mounts(codex).get(f"{WS}/.env")
    assert m and m["read_only"], f"mask {WS}/.env with the empty env-mask, read-only"
    mask = host_path(m["source"])
    assert mask.is_file() and mask.stat().st_size == 0 and mask.name != ".env"


def test_clone_locked_checks_are_read_only(codex):
    m = mounts(codex).get(f"{WS}/checks/locked")
    assert m and m["read_only"], "mount the clone's checks/locked again, read-only"
    assert same(host_path(m["source"]), CLONE / "checks" / "locked")


def test_home_is_tmpfs_and_only_the_codex_login_persists(codex):
    tmpfs = codex.get("tmpfs") or []
    tmpfs = [tmpfs] if isinstance(tmpfs, str) else tmpfs
    assert any(str(e).split(":", 1)[0] == HOME for e in tmpfs), f"mount {HOME} as tmpfs"
    under_home = {t: m for t, m in mounts(codex).items() if t == HOME or t.startswith(f"{HOME}/")}
    assert set(under_home) == {f"{HOME}/.codex"}, f"only {HOME}/.codex may persist, got {sorted(under_home)}"
    login = under_home[f"{HOME}/.codex"]
    assert login["type"] == "volume" and login["source"] == "cli-auth" and login["subpath"] == "codex"


def test_only_the_codex_folder_of_cli_auth_is_mounted(codex):
    # The other CLIs' logins (claude, vibe) live on the same volume: codex never sees them.
    cli_auth = {t: m for t, m in mounts(codex).items() if m["source"] == "cli-auth"}
    assert set(cli_auth) == {f"{HOME}/.codex"}, f"cli-auth mounted at {sorted(cli_auth)}"
    assert all(m["subpath"] == "codex" for m in cli_auth.values()), "mount only the codex sub-path of cli-auth"
    for target in mounts(codex):
        name = target.rstrip("/").rsplit("/", 1)[-1]
        assert name not in (".claude", ".vibe") and "/.claude/" not in target and "/.vibe/" not in target, target


def test_cli_auth_init_makes_the_codex_folder(compose):
    cmd = compose["services"]["cli-auth-init"].get("command") or ""
    cmd = " ".join(cmd) if isinstance(cmd, list) else str(cmd)
    assert "/cli-auth/codex" in cmd.split("chown", 1)[0] and "/cli-auth/codex" in cmd.split("chown", 1)[1]


def test_no_extra_privileges(codex):
    assert not codex.get("privileged")
    assert not codex.get("cap_add")
    assert not codex.get("devices")
    assert codex.get("network_mode") not in ("host",)
    assert codex.get("pid") != "host"
    assert not codex.get("ports"), "codex publishes no ports"
    assert not codex.get("env_file")
    assert str(codex.get("user", "")).split(":")[0] not in ("root", "0")


def test_security_opt_is_only_the_codex_seccomp_profile(codex):
    opts = codex.get("security_opt") or []
    assert len(opts) == 1, f"exactly one security_opt, got {opts}"
    kind, _, value = str(opts[0]).replace(":", "=", 1).partition("=")
    assert kind == "seccomp" and host_path(value) == (CODEX_DIR / "seccomp-codex.json").resolve(), opts


def test_limits_are_set(codex):
    limits = ((codex.get("deploy") or {}).get("resources") or {}).get("limits") or {}
    assert float(limits.get("cpus", 0)) > 0 and str(limits.get("memory", "")), "set cpu and memory limits"


# --- the seccomp profile --------------------------------------------------------------


@pytest.fixture(scope="module")
def profile() -> dict:
    return json.loads((CODEX_DIR / "seccomp-codex.json").read_text(encoding="utf-8"))


def test_profile_is_docker_default_plus_one_rule(profile):
    *base, added = profile["syscalls"]
    upstream = dict(profile, syscalls=base)
    digest = hashlib.sha256(json.dumps(upstream, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert digest == DOCKER_DEFAULT_SHA256, "everything but the last rule must be Docker's default profile"
    assert set(added["names"]) == USERNS_SYSCALLS and added["action"] == "SCMP_ACT_ALLOW"
    assert set(added) <= {"names", "action", "comment"}, "the added rule has no conditions to widen"
    assert profile["defaultAction"] == "SCMP_ACT_ERRNO"


def test_profile_never_allows_dangerous_syscalls_unconditionally(profile):
    for rule in profile["syscalls"]:
        unconditional = rule["action"] == "SCMP_ACT_ALLOW" and not (rule.get("includes") or {}).get("caps")
        if unconditional and not rule.get("args"):
            hit = set(rule["names"]) & NEVER_UNCONDITIONAL
            assert not hit, f"allowed without a capability: {sorted(hit)}"


# --- the image ------------------------------------------------------------------------


def test_codex_version_is_pinned_exactly():
    dockerfile = (CODEX_DIR / "Dockerfile").read_text(encoding="utf-8")
    m = re.search(r"^ARG CODEX_VERSION=(\S+)$", dockerfile, re.MULTILINE)
    assert m and re.fullmatch(r"\d+\.\d+\.\d+", m.group(1)), "pin @openai/codex to an exact stable x.y.z"
    assert '"@openai/codex@${CODEX_VERSION}"' in dockerfile


def test_requirements_are_root_owned_and_the_user_is_not_root():
    dockerfile = (CODEX_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert re.search(
        r"COPY --chown=root:root --chmod=0644 requirements\.toml /etc/codex/requirements\.toml", dockerfile
    )
    users = re.findall(r"^\s*USER\s+(\S+)", dockerfile, re.MULTILINE)
    assert users and users[-1].split(":")[0] not in ("root", "0")


def test_requirements_lock_the_sandbox_login_mcp_and_secrets():
    req = tomllib.loads((CODEX_DIR / "requirements.toml").read_text(encoding="utf-8"))
    assert req.get("allowed_sandbox_modes") == ["read-only", "workspace-write"]
    assert req.get("cli_auth_credentials_store") == "file"
    assert req.get("check_for_update_on_startup") is False
    assert req.get("allowed_web_search_modes") == ["disabled"]
    assert isinstance(req.get("mcp_servers"), dict) and set(req["mcp_servers"]) <= {"arguswatch"}
    deny = (req.get("permissions") or {}).get("filesystem", {}).get("deny_read") or []
    assert "/worktrees/**/.env" in deny and "/home/agent/.codex/auth.json" in deny


def test_user_config_keeps_history_updates_and_network_off():
    cfg = tomllib.loads((CODEX_DIR / "config.toml").read_text(encoding="utf-8"))
    assert cfg.get("sandbox_mode") in ("read-only", "workspace-write")
    assert cfg.get("cli_auth_credentials_store") == "file"
    assert cfg.get("check_for_update_on_startup") is False
    assert (cfg.get("history") or {}).get("persistence") == "none"
    assert (cfg.get("sandbox_workspace_write") or {}).get("network_access") is False
    assert (cfg.get("analytics") or {}).get("enabled") is False
    assert not cfg.get("mcp_servers"), "no MCP server in the user config"
