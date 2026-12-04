"""MVP item 3: boot setup on the Windows host: `uv run pytest -m host`.

Read-only: queries services, power settings, the registry and Docker Desktop's settings.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = [pytest.mark.host, pytest.mark.skipif(sys.platform != "win32", reason="Windows host only")]


def ps(command: str) -> str:
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert r.returncode == 0, r.stderr.strip()[-300:]
    return r.stdout.strip()


def test_tailscale_runs_as_an_automatic_service():
    out = ps('Get-Service Tailscale | ForEach-Object { "$($_.Status) $($_.StartType)" }')
    assert out == "Running Automatic", out


def test_tailscale_runs_unattended():
    # Unattended mode keeps the tailnet (and the SSH backup path) up before anyone signs in.
    r = subprocess.run(["tailscale", "debug", "prefs"], capture_output=True, text=True, timeout=30, check=False)
    assert r.returncode == 0, "tailscale debug prefs failed"
    prefs = json.loads(r.stdout)
    # ForceDaemon is the Windows name; RunUnattended accepted in case a later version renames it.
    unattended = prefs.get("ForceDaemon") is True or prefs.get("RunUnattended") is True
    del prefs  # only the bool reaches the assert
    assert unattended, "turn on Tailscale's 'Run unattended'"


@pytest.mark.parametrize("setting", ["STANDBYIDLE", "HIBERNATEIDLE"])
def test_pc_never_sleeps_on_ac(setting):
    out = ps(f"powercfg /query SCHEME_CURRENT SUB_SLEEP {setting}")
    m = re.search(r"Current AC Power Setting Index:\s*0x([0-9a-f]+)", out, re.IGNORECASE)
    assert m and int(m.group(1), 16) == 0, f"{setting} on AC must be 0 (never)"


def test_no_windows_auto_login():
    out = ps("(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Winlogon').AutoAdminLogon")
    assert out != "1", "auto-login must stay off"


def test_docker_desktop_starts_at_sign_in():
    settings = Path(os.environ["APPDATA"]) / "Docker" / "settings-store.json"
    assert settings.is_file(), f"{settings} not found"
    auto_start = json.loads(settings.read_text(encoding="utf-8")).get("AutoStart") is True
    assert auto_start, "turn on Docker Desktop's 'Start Docker Desktop when you sign in'"
