import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.skipif(sys.platform != "win32", reason="requires Windows PowerShell 5.1")
def test_existing_backup_blocks_image_tag_and_build(tmp_path, monkeypatch):
    checkout = tmp_path / "checkout with spaces"
    script = checkout / "scripts/codex_image.ps1"
    lock = checkout / "docker/codex/wheels.lock"
    script.parent.mkdir(parents=True)
    lock.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / "scripts/codex_image.ps1", script)
    shutil.copyfile(ROOT / "docker/codex/wheels.lock", lock)

    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "docker.cmd").write_bytes(b'@"%STEP5_TEST_PYTHON%" "%~dp0fake_docker.py" %*\n')
    (fake / "fake_docker.py").write_text(
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "args = sys.argv[1:]\n"
        'with Path(os.environ["STEP5_TEST_DOCKER_LOG"]).open("a", encoding="utf-8", newline="\\n") as log:\n'
        '    log.write(json.dumps(args) + "\\n")\n'
        'if args == ["image", "ls", "--quiet", "--filter", "reference=arguswatch-codex:pre-checks"]:\n'
        '    print("9f936a1f95da")\n',
        encoding="utf-8",
        newline="\n",
    )
    log = tmp_path / "docker.jsonl"
    monkeypatch.setenv("PATH", str(fake), prepend=";")
    monkeypatch.setenv("STEP5_TEST_PYTHON", sys.executable)
    monkeypatch.setenv("STEP5_TEST_DOCKER_LOG", str(log))

    result = subprocess.run(
        [
            "powershell.exe",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script),
        ],
        cwd=checkout,
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )

    assert result.returncode == 1
    assert "The Codex backup tag already exists." in result.stderr
    assert [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] == [
        ["image", "ls", "--quiet", "--filter", "reference=arguswatch-codex:pre-checks"]
    ]
