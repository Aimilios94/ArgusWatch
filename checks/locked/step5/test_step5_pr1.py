import builtins
import io
import os
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import session_host

ROOT = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("inherited", [False, True], ids=["missing", "inherited"])
def test_compose_env_uses_all_seven_inert_settings(monkeypatch, inherited):
    names = (
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "POSTGRES_DB",
        "REDIS_PASSWORD",
        "MCP_TOKEN_SECRET",
        "WEBAUTHN_RP_ID",
        "WEBAUTHN_ORIGIN",
    )
    for name in names:
        if inherited:
            monkeypatch.setenv(name, "synthetic")
        else:
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("COMPOSE_DISABLE_ENV_FILE", "0")
    monkeypatch.setenv("COMPOSE_ENV_FILES", "synthetic.conf")

    env = session_host.compose_env()

    assert {name: env.get(name) for name in names} == dict.fromkeys(names, "unused")
    assert env["COMPOSE_DISABLE_ENV_FILE"] == "1"
    assert "COMPOSE_ENV_FILES" not in env


@pytest.mark.parametrize("kind", ["nonempty", "reparse"])
def test_launcher_refuses_unsafe_clone_env_without_open_or_subprocess(tmp_path, monkeypatch, capsys, kind):
    clone_env = tmp_path / ".env"
    fixture = tmp_path / "synthetic-placeholder"
    fixture.write_bytes(b"synthetic\n" if kind == "nonempty" else b"")
    fixture.replace(clone_env)
    if kind == "reparse":
        original_lstat = Path.lstat

        def reparse_lstat(path, /, **kwargs):
            info = original_lstat(path, **kwargs)
            if path == clone_env:
                return SimpleNamespace(
                    st_mode=info.st_mode,
                    st_size=info.st_size,
                    st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT,
                )
            return info

        monkeypatch.setattr(Path, "lstat", reparse_lstat)

    def guard_open(opener):
        def guarded_open(file, /, *args, **kwargs):
            if not isinstance(file, int) and Path(os.fsdecode(file)).absolute() == clone_env:
                pytest.fail("The launcher opened the clone env path.")
            return opener(file, *args, **kwargs)

        return guarded_open

    def refuse_process(*args, **kwargs):
        pytest.fail("The launcher started a subprocess before refusing the clone.")

    for module in (builtins, io, os):
        monkeypatch.setattr(module, "open", guard_open(module.open))
    monkeypatch.setattr(session_host.subprocess, "Popen", refuse_process)

    assert session_host.main(["start"], root=tmp_path, clone_path=tmp_path) == 1
    assert capsys.readouterr() == ("", "Session launcher unavailable.\n")


def test_codex_image_pins_0_177_4():
    dockerfile = (ROOT / "docker/codex/Dockerfile").read_text(encoding="utf-8")
    assert [line for line in dockerfile.splitlines() if line.startswith("ARG CODEX_VERSION=")] == [
        "ARG CODEX_VERSION=0.177.4"
    ]


def test_generated_rule_11_describes_the_clone_and_mask():
    guide = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    (rule,) = [line for line in guide.splitlines() if line.startswith("11. ")]
    assert (
        r"Codex CLI runs in its own `codex` container, sandboxed (`workspace-write`), in `C:\Worktrees\ArgusWatch-codex`, "
        "a clone with no push credentials or secret env file. "
        "The read-only Docker mask may leave an empty regular mount-point placeholder."
    ) in rule
