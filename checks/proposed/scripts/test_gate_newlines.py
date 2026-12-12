import subprocess

import pytest

from scripts import gate


@pytest.mark.parametrize(
    "call",
    [
        "path.write_text(value)",
        'path.write_text(d, "utf-8", None)',
        'open(path, "w")',
        'open(p, "a")',
        'open(p, "x")',
        'open(p, "w+")',
        'open(p, "a+")',
        'open(p, "x+")',
        'open(file=path, mode="w+t")',
        'io.open(path, "wt")',
        'io.open(p, "a+", -1, "utf-8", None)',
        'builtins.open(p, "x", -1, "utf-8", None)',
        'Path(p).open("a")',
        'Path(p).open("w")',
        'target.open("a")',
        'target.tarfile.open("w")',
        'p.open(mode="x+")',
        'p.open("w+", -1, "utf-8", None)',
    ],
)
def test_reports_source_line(call):
    assert gate.check_newlines({"example.py": f"# first line\n{call}\n"}) == (
        ["example.py:2: text write requires newline="],
        [],
    )


@pytest.mark.parametrize(
    "call",
    [
        r'path.write_text(value, newline="\n")',
        r'path.write_text(d, "utf-8", None, "\n")',
        "path.write_bytes(data)",
        r'open(path, "w", newline="\n")',
        r'open(p, "a+", -1, "utf-8", None, "\n")',
        r'io.open(p, "w+", -1, "utf-8", None, "\n")',
        r'builtins.open(p, "x+", -1, "utf-8", None, "\n")',
        r'Path(p).open("a", -1, "utf-8", None, "\n")',
        r'p.open(mode="x", newline="\n")',
        'open(path, mode="wb")',
        'open(p, "ab")',
        'p.open("xb+")',
        'open(path, "w+b")',
        "open(path)",
        'open(path, "r")',
        'p.open("r+")',
        'tarfile.open(fileobj=b, mode="w")',
        'tarfile.open("x.tar", "w")',
        'zipfile.open("member", mode="w")',
        'gzip.open(p, "w")',
        'archive.open(fileobj=b, mode="w")',
        "p.open()",
        '"path.write_text(value)"',
    ],
)
def test_permitted_calls(call):
    assert gate.check_newlines({"example.py": call}) == ([], [])


@pytest.mark.parametrize(
    "receiver",
    ["tarfile", "zipfile", "gzip", "bz2", "lzma", "codecs", "os", "shelve", "dbm", "wave", "webbrowser", "Image"],
)
def test_exempt_open_receivers(receiver):
    # With mode=, the gate can see the write mode even if it treats the call as Path.open.
    assert gate.check_newlines({"example.py": f'{receiver}.open(p, mode="w")'}) == ([], [])


def test_windows_gate_rejects_linux_venv_and_removes_stale_warnings(tmp_path, capsys):
    (tmp_path / ".venv/bin").mkdir(parents=True)
    warnings_file = tmp_path / "runs/gate/warnings.txt"
    warnings_file.parent.mkdir(parents=True)
    warnings_file.write_text("stale warning\n", encoding="utf-8", newline="\n")

    assert gate.main(["--checkout", str(tmp_path)]) == 2
    assert "this checkout has a Linux .venv" in capsys.readouterr().out
    assert not warnings_file.exists()


def test_gate_fails_for_existing_write_in_changed_file(tmp_path, monkeypatch, capsys):
    source = "p.write_text(s)\n# new comment\n"
    for name in ("changed.py", "unchanged.py", "notes.md"):
        (tmp_path / name).write_text(source, encoding="utf-8", newline="\n")
    monkeypatch.setattr(gate, "changed_files", lambda *args: (["changed.py", "deleted.py", "notes.md"], True))
    monkeypatch.setattr(gate, "ruff", lambda *args: [])
    monkeypatch.setattr(gate, "_git", lambda *args: "test-head")
    result = "x.py::test_a PASSED  [100%]\n===== 1 passed in 0.01s =====\n"
    monkeypatch.setattr(gate, "run_linux", lambda *args: (result, 0))
    warnings_file = tmp_path / "runs/gate/warnings.txt"
    warnings_file.parent.mkdir(parents=True)
    warnings_file.write_text("WARN newline: checks/locked/old.py:1\n", encoding="utf-8", newline="\n")

    assert gate.main(["--linux-only", "--checkout", str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "GATE FAIL win=skipped linux=1/0/0 ruff=ok newline=1 scope=ok locked=ok parity=n/a"
    ]
    assert warnings_file.read_bytes() == b""
    report = (tmp_path / "runs/gate/gate_failures.md").read_text(encoding="utf-8")
    assert "changed.py:1: text write requires newline=" in report
    assert "unchanged.py" not in report and "notes.md" not in report


def test_gate_warns_for_newline_hits_in_approved_locked_replacement(tmp_path, monkeypatch, capsys):
    path = "checks/locked/example/test_replaced.py"
    locked_file = tmp_path / path
    locked_file.parent.mkdir(parents=True)
    locked_file.write_text('p.write_text(s)\nopen(p, "w")\n', encoding="utf-8", newline="\n")
    monkeypatch.setattr(gate, "changed_files", lambda *args: ([path], True))
    monkeypatch.setattr(gate, "ruff", lambda *args: [])
    monkeypatch.setattr(gate, "_git", lambda *args: "test-head")
    result = "x.py::test_a PASSED  [100%]\n===== 1 passed in 0.01s =====\n"
    monkeypatch.setattr(gate, "run_linux", lambda *args: (result, 0))
    monkeypatch.setattr(gate, "run_windows", lambda *args: (result, 0))

    assert gate.main(["--checkout", str(tmp_path), "--run", str(tmp_path / "reports"), "--allow-locked", path]) == 0
    warnings = [f"WARN newline: {path}:1", f"WARN newline: {path}:2"]
    assert capsys.readouterr().out.splitlines() == [
        *warnings,
        "GATE PASS win=1/0/0 linux=1/0/0 ruff=ok newline=ok scope=ok locked=ok parity=ok",
    ]
    assert (tmp_path / "runs/gate/warnings.txt").read_bytes() == ("\n".join(warnings) + "\n").encode()


def test_changed_paths_keep_spaces_and_unicode(tmp_path):
    def git(*args):
        subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
        )

    git("init", "-b", "feat/test")
    (tmp_path / "old file.py").write_text("pass\n", newline="\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "base")
    git("update-ref", "refs/remotes/github/master", "HEAD")
    (tmp_path / "café.py").write_text("pass\n", newline="\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-m", "add file")
    git("mv", "old file.py", "new file.py")
    (tmp_path / "untracked file.py").write_text("pass\n", newline="\n", encoding="utf-8")
    assert gate.changed_files(tmp_path, "refs/remotes/github/master") == (
        ["café.py", "new file.py", "untracked file.py"],
        True,
    )
    with pytest.raises(ValueError, match="Base must be refs/remotes/github/master"):
        gate.changed_files(tmp_path, "HEAD")
