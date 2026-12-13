import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="requires Windows PowerShell 5.1")


@pytest.fixture
def fake_docker(tmp_path, monkeypatch):
    root = tmp_path / "copy with spaces"
    script = root / "scripts/codex_image.ps1"
    lock = root / "docker/codex/wheels.lock"
    script.parent.mkdir(parents=True)
    lock.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "scripts/codex_image.ps1", script)
    shutil.copyfile(ROOT / "docker/codex/wheels.lock", lock)
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "docker.cmd").write_bytes(b'@"%CODEX_TEST_PYTHON%" "%~dp0fake_docker.py" %*\r\n')
    (fake / "fake_docker.py").write_text(
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "args = sys.argv[1:]\n"
        'with Path(os.environ["CODEX_TEST_DOCKER_LOG"]).open("a", encoding="utf-8", newline="\\n") as log:\n'
        '    log.write(json.dumps(args) + "\\n")\n'
        'if args[0] == "run":\n'
        '    sys.exit(int(os.environ["CODEX_TEST_DOWNLOAD_EXIT"]))\n',
        encoding="utf-8",
        newline="\n",
    )
    log = tmp_path / "docker.jsonl"
    monkeypatch.setenv("PATH", str(fake), prepend=";")
    monkeypatch.setenv("CODEX_TEST_PYTHON", sys.executable)
    monkeypatch.setenv("CODEX_TEST_DOCKER_LOG", str(log))
    monkeypatch.setenv("CODEX_TEST_DOWNLOAD_EXIT", "0")
    return root, script, log


def run_script(script, *args):
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script), *args],
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def test_dry_run_only_downloads_hash_locked_wheels(fake_docker):
    root, script, log = fake_docker
    result = run_script(script, "-DryRun", "-Root", str(root))
    assert result.returncode == 0, result.stderr
    codex = root / "docker/codex"
    (call,) = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert call[:6] == [
        "run",
        "--rm",
        "--mount",
        f"type=bind,source={codex / 'wheels.lock'},target=/wheels.lock,readonly",
        "--mount",
        f"type=bind,source={codex / 'wheels'},target=/wheels",
    ]
    assert call[6:11] == ["python:3.12.16-slim-trixie", "python", "-m", "pip", "download"]
    assert {"--require-hashes", "--only-binary=:all:"} <= set(call[11:])
    assert call[-4:] == ["-r", "/wheels.lock", "--dest", "/wheels"]
    assert (codex / "wheels").is_dir()


@pytest.mark.parametrize(
    "invocation",
    [["-File", r"scripts\codex_image.ps1", "-DryRun"], ["-Command", r".\scripts\codex_image.ps1 -DryRun"]],
    ids=["file", "by-name"],
)
def test_dry_run_as_the_owner_types_it(fake_docker, monkeypatch, invocation):
    # No -Root and no execution-policy override: exactly the owner's command, from inside a copy.
    root, _, log = fake_docker
    monkeypatch.delenv("PSExecutionPolicyPreference", raising=False)
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", *invocation],
        cwd=root,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    (call,) = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    lock = root / "docker/codex/wheels.lock"
    assert call[0] == "run"
    assert f"type=bind,source={lock},target=/wheels.lock,readonly" in call


def test_failed_download_stops_before_build_and_recreation(fake_docker, monkeypatch):
    _, script, log = fake_docker
    monkeypatch.setenv("CODEX_TEST_DOWNLOAD_EXIT", "7")
    result = run_script(script)
    assert result.returncode == 1
    assert "Codex wheel download failed." in result.stderr
    lookup, backup, download = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert lookup == ["image", "ls", "--quiet", "--filter", "reference=arguswatch-codex:pre-checks"]
    assert backup == ["image", "tag", "arguswatch-codex:local", "arguswatch-codex:pre-checks"]
    assert download[0] == "run"
