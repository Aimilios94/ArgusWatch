import re
import shlex
import tomllib
from pathlib import Path

import yaml
from packaging.markers import Marker

ROOT = Path(__file__).resolve().parents[3]
CODEX = ROOT / "docker/codex"


def test_wheels_lock_matches_uv_lock():
    packages = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))["package"]
    expected = {}
    for package in packages:
        if package["source"].get("virtual") == ".":
            continue
        artifacts = package.get("wheels", []) + ([package["sdist"]] if "sdist" in package else [])
        expected[(package["name"], package["version"])] = {artifact["hash"] for artifact in artifacts}

    requirements = (CODEX / "wheels.lock").read_text(encoding="utf-8").replace("\\\n", "")
    actual = {}
    markers = {}
    for line in requirements.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pin, separator, hashes = line.partition(" --hash=")
        match = re.fullmatch(r"([a-z0-9-]+)==([^\s;]+)(?:\s*;\s*(.+))?", pin.strip())
        assert match and separator, line
        name, version, marker = match.groups()
        digests = hashes.split("--hash=")
        assert all(re.fullmatch(r"sha256:[0-9a-f]{64}", digest.strip()) for digest in digests)
        assert (name, version) not in actual
        actual[(name, version)] = {digest.strip() for digest in digests}
        if marker is not None:
            markers[(name, version)] = Marker(marker)

    assert actual == expected
    # The export combines markers along dependency paths. Pin the resulting conditions.
    expected_markers = {
        "cffi": "platform_python_implementation != 'PyPy'",
        "colorama": "sys_platform == 'win32'",
        "httpcore2": "sys_platform != 'emscripten'",
        "httpx2-jsfetch": "sys_platform == 'emscripten'",
        "pycparser": "implementation_name != 'PyPy' and platform_python_implementation != 'PyPy'",
        "pywin32": "sys_platform == 'win32'",
        "truststore": "sys_platform != 'emscripten'",
    }
    assert markers == {
        (name, version): Marker(expected_markers[name]) for name, version in expected if name in expected_markers
    }


def test_dockerfile_installs_from_a_bind_mounted_wheelhouse():
    dockerfile = (CODEX / "Dockerfile").read_text(encoding="utf-8").replace("\\\n", " ")
    commands = [
        line for line in dockerfile.splitlines() if line.startswith("RUN ") and "/opt/checks/bin/python" in line
    ]
    (run,) = commands
    setup, install = run.split("&&")
    setup_args = shlex.split(setup)
    assert "--mount=type=bind,source=wheels,target=/wheels" in setup_args
    assert "--mount=type=bind,source=wheels.lock,target=/tmp/wheels.lock" in setup_args
    assert setup_args[-4:] == ["python", "-m", "venv", "/opt/checks"]
    args = shlex.split(install)
    assert args[:4] == ["/opt/checks/bin/python", "-m", "pip", "install"]
    assert {"--no-index", "--require-hashes", "--only-binary=:all:", "--find-links=/wheels"} <= set(args)
    assert "-r" in args
    lock_arg = args.index("-r")
    assert args[lock_arg + 1 : lock_arg + 2] == ["/tmp/wheels.lock"]


def test_compose_codex_service_has_no_network_settings():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))
    assert {
        "network_mode",
        "networks",
        "ports",
        "expose",
        "dns",
        "dns_opt",
        "dns_search",
        "extra_hosts",
        "links",
        "external_links",
        "mac_address",
        "hostname",
        "domainname",
    }.isdisjoint(compose["services"]["codex"])
