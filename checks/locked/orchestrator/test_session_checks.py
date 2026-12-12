import io
import json
import os
import subprocess
import sys

import pytest

from scripts import session_checks as checks
from scripts.session_host import check_clone

COMMIT = "a" * 40
BASE = "b" * 40
SAFE_HELP = (
    b"--worktree --approval-policy [ask|accept-edits] --enabled-tools --thinking [low|medium|high] "
    b"--prompt-file --max-turns --max-price --max-tokens --time-limit --output-dir"
)


@pytest.fixture
def host(tmp_path):
    root, clone, gate = (tmp_path / name for name in ("main", "clone", "gate"))
    root.mkdir()
    clone.mkdir()
    directory = root / "runs/host" / COMMIT
    calls = []
    replies = {"review": "NO FINDINGS\n", "exit": 0, "diff": b"diff about x", "ref": None}

    def runner(command, **kw):
        assert kw["cwd"] == root
        assert kw["env"]["UV_NO_ENV_FILE"] == "1"
        assert not kw.get("shell")
        assert str(clone) not in command or command[:2] in (["git", "fetch"], ["git", "ls-remote"])
        calls.append(command)
        out, code = "", 0
        if command[:2] == ["git", "fetch"]:
            out = f"* {'0' * 40} {COMMIT} FETCH_HEAD"
        elif command[:3] == ["git", "worktree", "add"]:
            gate.mkdir()
        elif command[0] == "docker":
            (gate / ".venv-linux/bin").mkdir(parents=True)
        elif command[:2] == ["git", "rev-parse"]:
            out = COMMIT
        elif command[:2] == ["git", "ls-remote"]:
            out = replies.get("clone_refs", f"{BASE}\trefs/remotes/github/master")
        elif command[:2] == ["git", "for-each-ref"]:
            out = replies.get("base_refs", f"refs/remotes/github/master commit {BASE}")
        elif command[:2] == ["git", "merge-base"]:
            assert command[2] == "refs/remotes/github/master"
            out = BASE
        elif command[:2] == ["git", "ls-tree"]:
            out = replies.get("tree", "")
        elif command[:2] == ["git", "diff"]:
            kw["stdout"].write(replies["diff"])
        elif command[:3] == ["git", "worktree", "list"] and replies["ref"]:
            out = f"worktree {tmp_path / 'review'}\0branch refs/heads/{replies['ref']}\0\0"
        elif command == ["vibe", "--help"]:
            assert kw["timeout"] == 10 and kw["stdin"] == subprocess.DEVNULL
            return subprocess.CompletedProcess(command, 0, replies.get("help", SAFE_HELP), b"")
        elif command[0] == "vibe":
            replies["ref"] = "vibe/" + command[2]
            assert kw["encoding"] is None
            assert kw["stdin"] == subprocess.DEVNULL
            assert kw["timeout"] == int(command[-3]) + 15
            if replies.get("timeout"):
                raise subprocess.TimeoutExpired(command, kw["timeout"], stderr=replies.get("stderr", b""))
            out, code = replies["review"].encode("utf-8"), replies["exit"]
            if "export" in replies:
                result = type(directory)(command[-1])
                result.mkdir()
                (result / "export.json").write_bytes(replies["export"])
            return subprocess.CompletedProcess(command, code, out, replies.get("stderr", b""))
        elif str(root / "scripts/gate.py") in command:
            out = "GATE PARTIAL win=skipped" if "--linux-only" in command else "GATE PASS win=1/0/0"
            code = replies.get("gate_exit", 0)
        return subprocess.CompletedProcess(command, code, out, "")

    def invoke(action, *args):
        return checks.main([action, "--branch", *args], root, clone, check_clone, checkout=gate, runner=runner)

    return invoke, calls, replies, clone, directory


@pytest.mark.parametrize("branch", ["master", "feat/-bad", "feat/a..b", "feat/a b", "feat/a:refs/heads/x", "chore/"])
def test_invalid_branch(host, branch):
    invoke, calls, *_ = host
    assert invoke("gate", branch) == 1
    assert calls == []


@pytest.mark.parametrize("action", ["review", "gate"])
@pytest.mark.parametrize(
    ("refs", "reason"),
    [
        (f"refs/remotes/github/master commit {BASE}\nrefs/heads/master commit {BASE}", "Local master exists"),
        (f"refs/heads/github/master commit {BASE}", "Missing or invalid base"),
        (f"refs/remotes/github/master commit {BASE} refs/heads/shadow", "Missing or invalid base"),
    ],
)
def test_refuses_stale_or_missing_base(host, action, refs, reason):
    invoke, calls, replies, _, directory = host
    replies["base_refs"] = refs
    assert invoke(action, "feat/x") == 1
    assert reason in (directory / "summary.txt").read_text()
    assert not any(c[0] in ("vibe", "docker") for c in calls)
    assert not (directory / "full_gate.json").exists()


@pytest.mark.parametrize(
    ("refs", "reason"),
    [
        (f"{BASE}\trefs/remotes/github/master\n{BASE}\trefs/heads/master", "Local master exists in the Codex clone"),
        (f"{COMMIT}\trefs/remotes/github/master", "Codex clone base must match"),
        ("", "Codex clone base must match"),
    ],
)
def test_review_checks_the_clones_copy_before_starting(host, refs, reason):
    invoke, calls, replies, _, directory = host
    replies["clone_refs"] = refs
    assert invoke("review", "feat/x") == 1
    assert reason in (directory / "summary.txt").read_text()
    assert not any(c[0] == "vibe" for c in calls)


@pytest.mark.parametrize(
    ("output", "code", "completed", "clean"),
    [
        ("NO FINDINGS", 0, True, True),
        ("SEVERITY: low | a.py:1 | typo", 0, True, True),
        ("SEVERITY: medium | a.py:1 | unsafe", 0, True, False),
        pytest.param("SEVERITY: high | a.py:1 | unsafe", 0, True, False, id="high-finding"),
        ("\r\nSEVERITY: low | a.py:1 | typo\r\n \t\r\nSEVERITY: medium | b.py:2 | unsafe\r\n", 0, True, False),
        ("", 0, False, False),
        (" \n\t", 0, False, False),
        ("NO FINDINGS\nextra", 0, False, False),
        ("NO FINDINGS\n\nSEVERITY: low | a.py:1 | typo", 0, False, False),
        ("# Findings\n\nSEVERITY: low | a.py:1 | typo", 0, False, False),
        ("```\nSEVERITY: low | a.py:1 | typo\n```", 0, False, False),
        ("NO FINDINGS", 2, False, False),
        ("SEVERITY: low | a.py | missing line", 0, False, False),
    ],
)
def test_review_and_full_gate(host, output, code, completed, clean):
    invoke, calls, replies, clone, directory = host
    replies.update(review=output, exit=code)
    assert invoke("review", "feat/x") == int(not completed)
    record = json.loads((directory / "review.json").read_text())
    assert record["clean"] is clean and record["commit"] == COMMIT
    assert record["counts"] == {
        "low": int("low | a.py:1" in output),
        "medium": int("medium" in output),
        "high": int("SEVERITY: high |" in output),
    }
    assert record["model"] == "default" and record["effort"] == "medium" and record["seconds"] >= 0
    assert record["tokens"] is None and record["cost_usd"] is None
    assert (directory / "review_output.txt").read_bytes() == output.encode("utf-8")
    vibe = next(call for call in calls if call[:2] == ["vibe", "--worktree"])
    name = vibe[2]
    assert not name.startswith("vibe")
    assert vibe == [
        "vibe",
        "--worktree",
        name,
        "--approval-policy",
        "ask",
        "--enabled-tools",
        "read_file",
        "--thinking",
        "medium",
        "--prompt-file",
        str(directory / "prompt.txt"),
        "--max-turns",
        "6",
        "--max-price",
        "0.5",
        "--max-tokens",
        "80000",
        "--time-limit",
        "300",
        "--output-dir",
        str(directory / "vibe-export"),
    ]
    assert calls[-2] == ["git", "worktree", "remove", str(clone.parent / "review")]
    assert calls[-1] == ["git", "branch", "-d", "vibe/" + name]
    assert "diff about x" in (directory / "prompt.txt").read_text()
    assert invoke("gate", "feat/x", "--full") == int(not clean)
    assert any(call[0] == "docker" for call in calls) is clean


@pytest.mark.parametrize("unsupported", [b"--approval-policy", b"--enabled-tools", b"--max-tokens", b"ask", b"medium"])
def test_refuses_review_and_probe_if_vibe_lacks_safety_options(host, unsupported):
    invoke, calls, replies, _, directory = host
    replies["help"] = SAFE_HELP.replace(unsupported, b"")
    for opts, location in [((), directory), (("--probe",), directory / "probe")]:
        assert invoke("review", "feat/x", *opts) == 1
        assert "Vibe safety options could not be verified." in (location / "summary.txt").read_text()
        assert not json.loads((location / "review.json").read_text())["clean"]
    assert [call for call in calls if call[0] == "vibe"] == [["vibe", "--help"]] * 2


@pytest.mark.parametrize(
    ("flag", "replacement"),
    [
        ("--approval-policy", None),
        ("--enabled-tools", None),
        ("--max-tokens", None),
        ("--approval-policy", "accept-edits"),
        ("--enabled-tools", "bash"),
        ("--thinking", "high"),
        ("--max-tokens", "--trust"),
        ("--max-tokens", "4001"),
        ("--time-limit", "31"),
    ],
)
def test_refuses_unsafe_command_before_spawning_vibe(flag, replacement):
    command = [
        "vibe",
        "--worktree",
        "review-test",
        "--approval-policy",
        "ask",
        "--enabled-tools",
        "read_file",
        "--thinking",
        "medium",
        "--prompt-file",
        "prompt.txt",
        "--max-turns",
        "1",
        "--max-price",
        "0.05",
        "--max-tokens",
        "4000",
        "--time-limit",
        "30",
        "--output-dir",
        "vibe-export",
    ]
    index = command.index(flag)
    if replacement is None:
        del command[index : index + 2]
    else:
        command[index + 1] = replacement
    with pytest.raises(checks.Refused, match="Unsafe Vibe review command refused"):
        checks.run_vibe(lambda *_args, **_kw: pytest.fail("launched Vibe"), command, timeout=45)


def test_probe_uses_safe_mode_and_cannot_create_review_receipt(host):
    invoke, calls, _, clone, directory = host
    assert invoke("review", "feat/x", "--probe") == 0
    probe_dir = directory / "probe"
    assert (probe_dir / "summary.txt").read_text() == f"PROBE CLEAN {COMMIT}\nNO FINDINGS\n"
    assert (probe_dir / "prompt.txt").read_text() == "Reply exactly NO FINDINGS. Do not use tools."
    assert not (clone / "runs/host" / f"{COMMIT}.txt").exists()
    assert not (directory / "review.json").exists()
    assert all(call[:2] != ["git", "diff"] for call in calls)
    vibe = next(call for call in calls if call[:2] == ["vibe", "--worktree"])
    assert vibe[3:] == [
        "--approval-policy",
        "ask",
        "--enabled-tools",
        "read_file",
        "--thinking",
        "medium",
        "--prompt-file",
        str(probe_dir / "prompt.txt"),
        "--max-turns",
        "1",
        "--max-price",
        "0.05",
        "--max-tokens",
        "4000",
        "--time-limit",
        "30",
        "--output-dir",
        str(probe_dir / "vibe-export"),
    ]


def test_review_failure_reports_trust_without_copying_stderr(host):
    invoke, _, replies, _, directory = host
    replies.update(
        review="",
        exit=1,
        stderr=b"Trust this folder? Credential: example-secret",
        export=b'{"stop_reason":"time_limit","usage":{"total_tokens":0}}',
    )
    assert invoke("review", "feat/x") == 1
    record = json.loads((directory / "review.json").read_text())
    assert (record["stop_reason"], record["tokens"], record["exit_code"]) == ("time_limit", 0, 1)
    assert record["diagnostic"] == "Vibe requested folder trust. The host did not grant it."
    assert record["diagnostic"] in (directory / "summary.txt").read_text()
    assert "example-secret" not in (directory / "summary.txt").read_text()


def test_probe_timeout_keeps_setup_diagnostic(host):
    invoke, _, replies, _, directory = host
    replies.update(timeout=True, stderr=b"Setup required")
    assert invoke("review", "feat/x", "--probe") == 1
    diagnostic = json.loads((directory / "probe/review.json").read_text())
    assert diagnostic["exit_code"] is None
    assert diagnostic["diagnostic"] == "Vibe requested setup. Complete it on the host before retrying."


@pytest.mark.parametrize(
    ("export", "model", "tokens", "cost"),
    [
        (
            {
                "config": {"active_model": "active", "catalog_recommended_model": "recommended"},
                "usage": {"total_tokens": 123, "cost_usd": 0.05},
            },
            "active",
            123,
            0.05,
        ),
        (
            {"config": {"catalog_recommended_model": "recommended"}, "usage": {"total_tokens": 0}, "cost_usd": 0},
            "recommended",
            0,
            0,
        ),
        ({"config": [], "usage": None}, "default", None, None),
        ({"usage": {"total_tokens": "123", "cost_usd": "0.05"}}, "default", None, None),
        (b"{broken", "default", None, None),
        (b"\xff", "default", None, None),
    ],
)
def test_review_export(host, export, model, tokens, cost):
    invoke, _, replies, _, directory = host
    replies["export"] = export if isinstance(export, bytes) else json.dumps(export).encode("utf-8")
    assert invoke("review", "feat/x") == 0
    record = json.loads((directory / "review.json").read_text())
    assert (record["model"], record["tokens"], record["cost_usd"]) == (model, tokens, cost)


@pytest.mark.parametrize("name", [".env.local", "nested/.ENV.prod", "nested/.env.example.bak", ".ENV.EXAMPLE"])
def test_tree_refuses_env_variants(host, name):
    invoke, calls, replies, _, directory = host
    replies["tree"] = f"100644 blob {BASE}\t{name}\0"
    assert invoke("review", "feat/x") == 1
    assert "Unsupported candidate tree entry." in (directory / "summary.txt").read_text()
    assert calls[-1] == ["git", "ls-tree", "-rz", COMMIT]


def test_tree_allows_env_example(host):
    invoke, _, replies, _, _ = host
    replies["tree"] = f"100644 blob {BASE}\tnested/.env.example\0"
    assert invoke("review", "feat/x") == 0


def test_gate_options(host):
    invoke, calls, _, clone, directory = host
    assert invoke("gate", "chore/a", "--scope", "x", "y", "--allow-locked", "z") == 0
    assert calls[0][-2:] == [str(clone), "refs/heads/chore/a"]
    assert calls[-1][-6:] == ["--scope", "x", "y", "--allow-locked", "z", "--linux-only"]
    docker = next(call for call in calls if call[0] == "docker")
    assert docker.count("-v") == 1 and "--env-file" not in docker
    assert "UV_PROJECT_ENVIRONMENT=.venv-linux" in docker and "arguswatch-codex:local" in docker
    assert (directory / "gate.txt").read_text().startswith("GATE PARTIAL")


def test_gate_refuses_leftover_protected_files(host):
    invoke, calls, _, clone, directory = host
    saved = directory.parent / "gate-protected"
    saved.mkdir(parents=True)
    (saved / ".git").write_bytes(b"saved checkout metadata")
    assert invoke("gate", "feat/x") == 1
    summary = (directory / "summary.txt").read_text()
    assert "Move the contents of runs/host/gate-protected back into the gate worktree before retrying." in summary
    assert (saved / ".git").read_bytes() == b"saved checkout metadata"
    assert not (clone.parent / "gate").exists()
    assert calls[-1] == ["git", "ls-tree", "-rz", COMMIT]


@pytest.mark.parametrize(
    ("commit", "low"),
    [
        pytest.param(None, 0, id="missing"),
        pytest.param(BASE, 0, id="wrong-commit"),
        pytest.param(COMMIT, True, id="boolean-low"),
    ],
)
def test_full_gate_requires_valid_review(host, commit, low):
    invoke, calls, _, _, directory = host
    if commit is not None:
        directory.mkdir(parents=True)
        (directory / "review.json").write_bytes(
            json.dumps({"clean": True, "commit": commit, "counts": {"high": 0, "medium": 0, "low": low}}).encode()
        )
    assert invoke("gate", "feat/x", "--full") == 1
    assert "Full gate requires a clean review of this commit." in (directory / "summary.txt").read_text()
    assert all(call[0] == "git" for call in calls)


def test_full_gate_pass_output_with_nonzero_exit(host):
    invoke, _, replies, _, directory = host
    assert invoke("review", "feat/x") == 0
    replies["gate_exit"] = 1
    assert invoke("gate", "feat/x", "--full") == 1
    assert (directory / "gate.txt").read_text() == "GATE PASS win=1/0/0"
    assert (directory / "summary.txt").read_text() == f"GATE FAIL\n{COMMIT}\n"
    assert not (directory / "full_gate.json").exists()


@pytest.mark.parametrize("component", ["runs", "runs/host", f"runs/host/{COMMIT}.txt"])
def test_linked_result_refused(host, component, tmp_path):
    invoke, calls, _, clone, _ = host
    path = clone / component
    path.parent.mkdir(parents=True, exist_ok=True)
    target = tmp_path / "outside"
    try:
        path.symlink_to(target, target_is_directory=path.suffix != ".txt")
    except OSError:
        pytest.skip("symlinks unavailable")
    assert invoke("review", "feat/x") == 1
    assert not target.exists() and all(call[0] == "git" for call in calls)


@pytest.mark.skipif(os.name != "nt", reason="Windows junctions only")
def test_clone_summary_refuses_junction(host, tmp_path):
    _, _, _, clone, _ = host
    target = tmp_path / "outside"
    target.mkdir()
    junction = clone / "runs"
    subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(target)], check=True, capture_output=True)
    try:
        with (
            pytest.raises(checks.Refused, match=r"^Linked path refused\.$"),
            checks.clone_summary(clone, COMMIT, check_clone),
        ):
            pytest.fail("junction accepted")
        assert not list(target.iterdir())
    finally:
        junction.rmdir()


@pytest.mark.parametrize("size", [20_000, 20_001])
def test_summary_size(host, size, capsys):
    invoke, _, replies, clone, directory = host
    prefix = "SEVERITY: low | a.py:1 | "
    replies["review"] = prefix + "x" * (size - len(f"REVIEW CLEAN {COMMIT}\n{prefix}\n"))
    assert invoke("review", "feat/x") == 0
    summary = (clone / "runs/host" / (COMMIT + ".txt")).read_text()
    assert summary == capsys.readouterr().out == (directory / "summary.txt").read_text()
    assert len(summary) == 20_000
    assert summary.endswith("[cut]\n") is (size > 20_000)


def test_review_cp1253_console(host, monkeypatch):
    invoke, _, replies, clone, directory = host
    finding = "SEVERITY: low | a.py:1 | café Ω\n"
    replies["review"] = finding
    with io.TextIOWrapper(io.BytesIO(), encoding="cp1253", errors="strict", newline="\n") as console:
        monkeypatch.setattr(sys, "stdout", console)
        assert invoke("review", "feat/x") == 0
        console.flush()
        assert console.buffer.getvalue().decode("cp1253") == f"REVIEW CLEAN {COMMIT}\n" + finding.replace("é", "?")
    assert (directory / "review_output.txt").read_bytes() == finding.encode("utf-8")
    for path in (directory / "summary.txt", clone / "runs/host" / (COMMIT + ".txt")):
        assert path.read_text(encoding="utf-8") == f"REVIEW CLEAN {COMMIT}\n" + finding


def test_oversized_prompt_revokes_old_review(host):
    invoke, calls, replies, _, directory = host
    empty_prompt, _ = checks.build_prompt.build("reviewer", checks.BRIEF, [], [""])
    replies["diff"] = b"x" * (200_000 - len(empty_prompt))
    assert invoke("review", "feat/x") == 0
    assert len((directory / "prompt.txt").read_text()) == 200_000
    replies["diff"] += b"x"
    assert invoke("review", "feat/x") == 1
    assert "Diff too big" in (directory / "summary.txt").read_text()
    assert sum(call[:2] == ["vibe", "--worktree"] for call in calls) == 1
    assert invoke("gate", "feat/x", "--full") == 1


def test_real_fetch_and_detached_checkout_reuse(tmp_path):
    root, clone, gate = (tmp_path / name for name in ("main", "clone", "gate"))

    def git(*args):
        return subprocess.run(["git", *map(str, args)], cwd=tmp_path, check=True, capture_output=True, text=True)

    git("init", "-b", "feat/seed", root)
    (root / "tracked").write_bytes(b"approved")
    git("-C", root, "add", "tracked")
    git("-C", root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-m", "base")
    git("-C", root, "update-ref", "refs/remotes/github/master", "HEAD")
    git("-C", root, "branch", "feat/test")
    git("clone", "--bare", root, clone)
    commit = git("-C", root, "rev-parse", "refs/remotes/github/master").stdout.strip()
    git("-C", clone, "update-ref", "refs/remotes/github/master", commit)
    for attempt in range(2):

        def runner(command, *, attempt=attempt, check, **kw):
            assert kw["cwd"] == root
            if command[0] == "git":
                assert str(clone) not in command or command[1] in ("fetch", "ls-remote")
                return subprocess.run(command, check=check, **kw)
            if command[0] == "docker":
                assert not (gate / ".git").exists() and not (gate / ".venv").exists()
                assert not (gate / "old").exists()
                (gate / "tracked").write_bytes(b"modified during sync")
                (gate / "junk").touch()
                (gate / ".venv").mkdir()
                (gate / ".venv/unsafe").touch()
                (gate / ".venv-linux/bin").mkdir(parents=True, exist_ok=True)
                output = ""
            else:
                assert command[command.index("--base") + 1] == "refs/remotes/github/master"
                assert not (gate / "junk").exists() and not (gate / ".venv/unsafe").exists()
                assert (gate / "tracked").read_bytes() == b"approved"
                assert git("-C", gate, "rev-parse", "HEAD").stdout.strip() == commit
                assert git("-C", gate, "branch", "--show-current").stdout.strip() == ""
                assert (gate / ".venv/keep").exists() == bool(attempt)
                output = "GATE PARTIAL win=skipped"
            return subprocess.CompletedProcess(command, 0, output, "")

        assert (
            checks.main(["gate", "--branch", "feat/test"], root, clone, check_clone, checkout=gate, runner=runner) == 0
        )
        if attempt == 0:
            (gate / ".venv").mkdir()
            (gate / ".venv/keep").touch()
            (gate / "old").touch()
            (gate / "tracked").write_bytes(b"leftover")


def test_host_lint_uses_trusted_import_and_config(tmp_path, monkeypatch):
    from scripts import gate

    source = tmp_path / "example.py"
    source.touch()
    calls = []

    def lint(command, **kw):
        assert kw["cwd"] == gate.ROOT
        assert command[1:4] == ["-I", "-m", "ruff"]
        assert command[command.index("--config") + 1] == str(gate.ROOT / "pyproject.toml")
        assert command[-2:] == ["--", str(source)]
        calls.append(command[4])
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", lint)
    assert gate.ruff(tmp_path, ["example.py"]) == []
    assert calls == ["check", "format"]


@pytest.mark.parametrize("size", [200_000, 200_001])
def test_review_output_byte_cap(host, size):
    invoke, _, replies, _, directory = host
    output = "é" * 100_000 + "x" * (size - 200_000)
    replies["review"] = output
    assert invoke("review", "feat/x") == 1
    raw = output.encode()
    assert (directory / "review_output.txt").read_bytes() == (raw if size == 200_000 else raw[:199_994] + b"\n[cut]")


def test_review_output_cut_inside_utf8_character(host):
    invoke, _, replies, _, directory = host
    prefix = "é" * 99_996 + "x"
    replies["review"] = prefix + "é" + "tail text"
    assert invoke("review", "feat/x") == 1
    assert (directory / "review_output.txt").read_bytes().decode("utf-8") == prefix + "\n[cut]"


@pytest.mark.parametrize("action", ["review", "gate", "failed full gate"])
def test_rerun_invalidates_full_pass(host, action):
    invoke, _, replies, _, directory = host
    assert invoke("review", "feat/x") == 0
    assert invoke("gate", "feat/x", "--full") == 0
    record = directory / "full_gate.json"
    assert json.loads(record.read_text()) == {"commit": COMMIT, "line": "GATE PASS win=1/0/0"}
    if action == "failed full gate":
        replies["tree"] = f"120000 blob {BASE}\tlink\0"
        assert invoke("gate", "feat/x", "--full") == 1
    elif action == "gate":
        # The fixture creates a fresh checkout for each successful mocked gate.
        import shutil

        shutil.rmtree(directory.parents[3] / "gate")
        assert invoke(action, "feat/x") == 0
    else:
        assert invoke(action, "feat/x") == 0
    assert not record.exists()
