import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def nr(monkeypatch, tmp_path):
    spec = importlib.util.spec_from_file_location("nightly_review", ROOT / "scripts" / "nightly_review.py")
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, mod)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "REPO", tmp_path)
    monkeypatch.setattr(mod, "ollama_up", lambda: True)
    monkeypatch.setattr(mod, "run_tests", lambda review: None)
    return mod


@pytest.fixture
def branch(nr, monkeypatch, tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    config = tmp_path / "gitconfig"
    config.write_text("", encoding="utf-8", newline="\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "test")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "test@example.invalid")
    monkeypatch.setattr(nr, "REPO", repo)
    nr.git("init", "-q", "-b", "feat/parts")
    nr.git("commit", "-q", "--allow-empty", "-m", "base")
    nr.git("update-ref", "refs/remotes/github/master", "HEAD")
    base = nr.git("rev-parse", "HEAD").strip()
    (repo / "a.py").write_text("value = 1\n" * 10, encoding="utf-8", newline="\n")
    nr.git("add", "a.py")
    nr.git("commit", "-q", "-m", "add code")
    tip = nr.git("rev-parse", "HEAD").strip()
    out = tmp_path / "out"
    out.mkdir()
    (out / "state.json").write_text(json.dumps({"feat/parts": base}) + "\n", encoding="utf-8", newline="\n")
    return base, tip, out


def run_nightly(nr, monkeypatch, out, day, *extra):
    args = ["nightly_review.py", "--repo", str(nr.REPO), "--out-dir", str(out), "--date", day, *extra]
    monkeypatch.setattr(sys, "argv", args)
    assert nr.main() == 0
    return (out / f"{day}.md").read_text(encoding="utf-8")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_next_night_resumes_mid_file_and_advances_state(nr, branch, monkeypatch):
    base, tip, out = branch
    state_path, parts_path = out / "state.json", out / "parts.json"
    diff = nr.number_lines(nr.git("diff", base, tip))
    split = (len(diff) + 1) // 2
    monkeypatch.setattr(nr, "CHUNK_CHARS", split)
    clock = SimpleNamespace(now=0)
    monkeypatch.setattr(nr, "time", SimpleNamespace(monotonic=lambda: clock.now))
    calls = []

    def ask(path, branch, chunk, label, rejected):
        calls.append((path, chunk, label))
        clock.now += 61
        return []

    monkeypatch.setattr(nr, "ask_model", ask)
    first = run_nightly(nr, monkeypatch, out, "2026-12-06", "--max-minutes", "1")
    assert "Model review: 1 of 2 diff parts" in first
    assert "a.py (part 2 of 2), time budget used up" in first
    assert calls == [("a.py", diff[:split], "part 1 of 2")]
    assert read_json(state_path) == {"github/master": base, "feat/parts": base}
    assert read_json(parts_path) == [hashlib.sha256(f"a.py\0{diff[:split]}".encode()).hexdigest()]

    calls.clear()
    second = run_nightly(nr, monkeypatch, out, "2026-12-07", "--max-minutes", "1")
    assert calls == [("a.py", diff[split:], "part 2 of 2")]
    assert "Model review: 1 of 1 diff parts" in second
    assert second.count("Diff parts reviewed on earlier nights and not repeated: 1.") == 1
    assert "skipped:" not in second
    assert read_json(state_path) == {"github/master": base, "feat/parts": tip}
    assert read_json(parts_path) == sorted(
        hashlib.sha256(f"a.py\0{chunk}".encode()).hexdigest() for chunk in (diff[:split], diff[split:])
    )

    calls.clear()
    run_nightly(nr, monkeypatch, out, "2026-12-08", "--max-minutes", "1")
    assert calls == []
    assert parts_path.read_bytes() == b"[]\n"


def test_part_id_follows_path_and_text_across_branches_and_part_numbers(nr, monkeypatch):
    calls = []
    monkeypatch.setattr(nr, "CHUNK_CHARS", 4)
    monkeypatch.setattr(nr, "ask_model", lambda path, branch, chunk, label, rejected: calls.append((path, chunk)) or [])
    review = nr.Review(nr.dt.date.today())
    old_id = hashlib.sha256(b"a.py\0same").hexdigest()
    other_old_id = hashlib.sha256(b"b.py\0seen").hexdigest()
    nr.model_review(
        review,
        [("feat/renamed", "a.py", "nextsame"), ("feat/other", "b.py", "sameseen")],
        nr.time.monotonic() + 60,
        {old_id, other_old_id, "0" * 64},
    )
    assert calls == [("a.py", "next"), ("b.py", "same")]
    assert review.reviewed_parts == {
        old_id,
        other_old_id,
        hashlib.sha256(b"a.py\0next").hexdigest(),
        hashlib.sha256(b"b.py\0same").hexdigest(),
    }
    assert (review.parts_total, review.parts_done, review.skipped, review.unfinished) == (2, 2, [], set())
    assert review.notes == ["Diff parts reviewed on earlier nights and not repeated: 2."]


@pytest.mark.parametrize("ollama_up", [True, False])
def test_unsuccessful_parts_are_not_saved(nr, branch, monkeypatch, ollama_up):
    base, _, out = branch
    monkeypatch.setattr(nr, "ollama_up", lambda: ollama_up)
    calls = []

    def ask(*args):
        calls.append(args[0])
        raise TimeoutError("slow")

    monkeypatch.setattr(nr, "ask_model", ask)
    report = run_nightly(nr, monkeypatch, out, "2026-12-07")
    assert calls == (["a.py"] if ollama_up else [])
    assert ("model error" if ollama_up else "Ollama not reachable") in report
    assert "- Model review: 0 of 1 diff parts\n" in report
    assert read_json(out / "parts.json") == []
    assert read_json(out / "state.json") == {"github/master": base, "feat/parts": base}


@pytest.mark.parametrize("no_model", [True, False])
def test_no_model_or_crashed_review_keeps_both_files(nr, branch, monkeypatch, no_model):
    _, _, out = branch
    parts = out / "parts.json"
    parts.write_text(json.dumps(["0" * 64]) + "\n", encoding="utf-8", newline="\n")
    state = out / "state.json"
    before = (state.read_bytes(), parts.read_bytes())
    calls = []
    monkeypatch.setattr(nr, "ask_model", lambda *args: calls.append(args[0]) or [])

    if no_model:
        report = run_nightly(nr, monkeypatch, out, "2026-12-07", "--no-model")
        assert "Model review turned off" in report
        assert calls == []
    else:

        def broken_render(*args):
            raise RuntimeError("after model review")

        monkeypatch.setattr(nr, "render", broken_render)
        report = run_nightly(nr, monkeypatch, out, "2026-12-07")
        assert "The review crashed" in report
        assert calls == ["a.py"]
    assert (state.read_bytes(), parts.read_bytes()) == before


def test_report_write_failure_keeps_progress_files(nr, branch, monkeypatch):
    base, _, out = branch
    parts = out / "parts.json"
    previous_parts = json.dumps(["0" * 64]).encode() + b"\n"
    parts.write_bytes(previous_parts)
    calls = []
    monkeypatch.setattr(nr, "ask_model", lambda *args: calls.append(args[0]) or [])
    write_text = Path.write_text

    def fail_report(path, *args, **kwargs):
        if path == out / "2026-12-07.md":
            raise OSError("report write failed")
        return write_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", fail_report)
    with pytest.raises(OSError, match="report write failed"):
        run_nightly(nr, monkeypatch, out, "2026-12-07")

    assert calls == ["a.py"]
    assert parts.read_bytes() == previous_parts
    assert read_json(out / "state.json") == {"feat/parts": base}


@pytest.mark.parametrize(
    "contents",
    [None, "{", "{}", '"wrong type"', json.dumps(["0" * 64, 1]), json.dumps(["0" * 64, "not a hash"])],
)
def test_missing_corrupt_or_malformed_parts_are_ignored(nr, tmp_path, contents):
    path = tmp_path / "parts.json"
    if contents is not None:
        path.write_text(contents, encoding="utf-8", newline="\n")
    assert nr.load_parts(path) == set()


def test_excessively_nested_parts_are_ignored(nr, tmp_path):
    path = tmp_path / "parts.json"
    depth = 10_000
    path.write_text("[" * depth + "]" * depth, encoding="utf-8", newline="\n")
    assert nr.load_parts(path) == set()
