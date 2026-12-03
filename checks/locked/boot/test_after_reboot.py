"""Week 1 "Done when": run right after a reboot and sign-in: `uv run pytest -m reboot`.

Every service must have started after the last Windows boot, by itself, and be healthy.
"""

import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

pytestmark = [pytest.mark.reboot, pytest.mark.skipif(sys.platform != "win32", reason="Windows host only")]

ROOT = Path(__file__).resolve().parents[3]
COMPOSE = ["docker", "compose", "-f", str(ROOT / "docker-compose.yml")]
SERVICES = ["postgres", "redis", "worker"]


def run(args: list[str]) -> str:
    r = subprocess.run(args, capture_output=True, text=True, timeout=120, check=False)
    assert r.returncode == 0, r.stderr.strip()[-300:]
    return r.stdout.strip()


def last_boot() -> datetime:
    out = run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "(Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime().ToString('o')",
        ]
    )
    return datetime.fromisoformat(out)


def state(svc: str) -> dict:
    """The container's State, or {} while Docker or the container isn't up yet."""
    r = subprocess.run([*COMPOSE, "ps", "-q", svc], capture_output=True, text=True, timeout=60, check=False)
    cid = r.stdout.strip()
    if r.returncode != 0 or not cid:
        return {}
    r = subprocess.run(["docker", "inspect", cid], capture_output=True, text=True, timeout=60, check=False)
    return json.loads(r.stdout)[0]["State"] if r.returncode == 0 else {}


@pytest.mark.parametrize("svc", SERVICES)
def test_service_came_back_after_the_reboot(svc):
    # Docker Desktop may still be starting right after sign-in: wait up to 5 minutes.
    deadline = time.monotonic() + 300
    while (s := state(svc)).get("Health", {}).get("Status") != "healthy" and time.monotonic() < deadline:
        time.sleep(5)
    assert s, f"{svc} is not running 5 minutes after the check started"
    assert s.get("Health", {}).get("Status") == "healthy", f"{svc}: {s.get('Status')}"
    started = datetime.fromisoformat(s["StartedAt"][:26].rstrip("Z") + "Z")  # Docker gives nanoseconds
    assert started > last_boot(), f"{svc} started before the last boot: it was not restarted by the reboot"
