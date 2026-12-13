import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_harvest_main_prints_on_a_cp1253_console(tmp_path):
    learning = tmp_path / "docs/learning"
    learning.mkdir(parents=True)
    (learning / "process.md").write_text(
        "# Process\n\n## Promotions\n\n"
        "| Date | Name | Before → after | Expected effect | Measure | Status |\n"
        "|---|---|---|---|---|---|\n"
        "| 2026-12-12 | δοκιμή → | a → b | effect | measure | worse |\n",
        encoding="utf-8",
        newline="\n",
    )
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/harvest_check.py"), "--root", str(tmp_path), "--dry-run"],
        env={**os.environ, "PYTHONIOENCODING": "cp1253:strict"},
        capture_output=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.decode("cp1253").splitlines() == [
        "ALARM promotion: promotion 'δοκιμή ?' made things worse and is not reverted"
    ]
