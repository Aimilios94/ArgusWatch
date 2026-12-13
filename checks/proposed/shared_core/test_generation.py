import shutil
import subprocess
from pathlib import Path

import pytest

from scripts import build_prompt, generate_core, session_host, shared_core

REPO = Path(__file__).resolve().parents[3]
REVIEWER = "docs/prompts/reviewer/review.md"
DOT = "docs/prompts/dot/checklist.md"
TASK = "docs/prompts/codex/task.md"
CLAUDE_COMMANDS = "docs/generated/claude/commands/"


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "checkout"
    shutil.copytree(REPO / "shared_core", root / "shared_core")
    for role in ("codex", "reviewer"):
        relative = f"docs/learning/expertise/{role}.md"
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / relative, target)
    shutil.copyfile(REPO / "docs/LESSONS.md", root / "docs/LESSONS.md")
    return root


def append(root, name, suffix="\nExtra evidence.\n"):
    with (root / name).open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(suffix)


def replace(root, name, old, new):
    path = root / name
    before = path.read_text(encoding="utf-8")
    assert old in before
    path.write_text(before.replace(old, new, 1), encoding="utf-8", newline="\n")


def test_reproducible_outputs(tree, tmp_path):
    other = shutil.copytree(tree, tmp_path / "same-inputs")
    for path in other.rglob("*"):
        if path.is_file():
            path.write_bytes(path.read_text(encoding="utf-8").replace("\n", "\r\n").encode())
    assert generate_core.generate(tree, write=True) == generate_core.generate(other, write=True) == 0
    expected = shared_core.render_outputs(tree)
    assert set(expected) == set(shared_core.OUTPUT_ROLES)
    headers = {
        shared_core.HEADER.match(item.data, shared_core.header_offset(item.data))[0] for item in expected.values()
    }
    assert len(headers) == 10
    for path, item in expected.items():
        assert item.data == (tree / path).read_bytes() == (other / path).read_bytes()
    assert (tree / "CLAUDE.md").read_text().splitlines()[1:] == ["@AGENTS.md"]
    for path in shared_core.PILOT_PATHS:
        assert len(expected[path].data.decode()) < 3500
    for command in ("start-session", "end-session", "review-gate"):
        data = expected[f"{CLAUDE_COMMANDS}{command}.md"].data
        assert data.startswith(b"---\n")
        assert shared_core.HEADER.match(data, shared_core.header_offset(data))
    assert expected[REVIEWER].data.count(b"# Reviewer expertise") == 1
    assert expected[REVIEWER].data.count(b"Every finding must include a file:line") == 1
    assert expected[DOT].data.count(b"Review checklist point 11") == 1
    assert expected[DOT].data.count(b"Review checklist point 12") == 1
    assert b"Sources and what" not in expected[DOT].data
    prior = {path: (tree / path).stat().st_mtime_ns for path in expected}
    assert generate_core.generate(tree, write=True) == generate_core.generate(tree) == 0
    assert prior == {path: (tree / path).stat().st_mtime_ns for path in expected}


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("shared_core/rules/agents.md", {"AGENTS.md"}),
        ("shared_core/roles/builder.md", {"AGENTS.md"}),
        ("shared_core/roles/coder.md", {TASK}),
        ("shared_core/roles/reviewer.md", {REVIEWER}),
        ("shared_core/roles/relay.md", {DOT}),
        ("shared_core/relay/checklist.md", {DOT}),
        ("shared_core/commands/coder/start-session.md", {shared_core.PILOT_PATHS[0]}),
        ("shared_core/commands/coder/end-session.md", {shared_core.PILOT_PATHS[1]}),
        ("shared_core/commands/start-session.md", {CLAUDE_COMMANDS + "start-session.md"}),
        ("shared_core/commands/end-session.md", {CLAUDE_COMMANDS + "end-session.md"}),
        ("shared_core/commands/review-gate.md", {CLAUDE_COMMANDS + "review-gate.md", REVIEWER}),
        ("shared_core/skills/index.md", {CLAUDE_COMMANDS + "review-gate.md"}),
        ("docs/learning/expertise/reviewer.md", {REVIEWER}),
        ("docs/learning/expertise/codex.md", set()),
        ("docs/learning/expertise/claude-builder.md", set()),
        ("docs/LESSONS.md", set()),
        ("shared_core/lessons/index.md", set()),
    ],
)
def test_hash_inputs(tree, source, expected):
    before = shared_core.render_outputs(tree)
    append(tree, source)
    after = shared_core.render_outputs(tree)
    assert {path for path in before if before[path].data != after[path].data} == expected


def test_selected_records(tree):
    before = shared_core.render_outputs(tree)
    replace(tree, "shared_core/index.toml", "runs the approved checklist", "uses the approved checklist")
    assert diff(tree, before) == {DOT}
    before = shared_core.render_outputs(tree)
    replace(
        tree,
        "shared_core/disclosure.toml",
        'always = ["relay-duties", "handoff pointers"]\non_demand = ["relay-checklist", "review evidence",',
        'always = ["relay-duties", "relay-checklist", "handoff pointers"]\non_demand = ["review evidence",',
    )
    assert diff(tree, before) == {DOT}
    before = shared_core.render_outputs(tree)
    replace(tree, "shared_core/roster.toml", "gpt-6.2-sol/medium", "SOL/medium")
    assert diff(tree, before) == {*shared_core.PILOT_PATHS, TASK}
    before = shared_core.render_outputs(tree)
    append(tree, "shared_core/adapters/dot.toml", "\n# Adapter input changed\n")
    assert diff(tree, before) == {DOT}
    before = shared_core.render_outputs(tree)
    shutil.copyfile(tree / "shared_core/adapters/dot.toml", tree / "shared_core/adapters/relay.toml")
    replace(tree, "shared_core/roster.toml", 'adapter = "dot"', 'adapter = "relay"')
    assert diff(tree, before) == {DOT}
    before = shared_core.render_outputs(tree)
    append(tree, "shared_core/adapters/codex.toml", "\n# Adapter input changed\n")
    assert diff(tree, before) == {*shared_core.PILOT_PATHS, TASK}
    before = shared_core.render_outputs(tree)
    replace(tree, "shared_core/roster.toml", '"Mistral Large 4"', '"mistral-large-4"')
    assert diff(tree, before) == {REVIEWER}
    before = shared_core.render_outputs(tree)
    append(tree, "shared_core/adapters/vibe.toml", "\n# Adapter input changed\n")
    assert diff(tree, before) == {REVIEWER}


def diff(root, before):
    return {path for path, output in shared_core.render_outputs(root).items() if output.data != before[path].data}


def test_selective_updates_and_tampering(tree):
    assert generate_core.generate(tree, write=True) == 0
    prior = {path: (tree / path).stat().st_mtime_ns for path in shared_core.OUTPUT_ROLES if path != DOT}
    append(tree, "shared_core/relay/checklist.md")
    assert generate_core.generate(tree) == 1
    assert generate_core.generate(tree, write=True) == 0
    assert prior == {path: (tree / path).stat().st_mtime_ns for path in prior}
    append(tree, DOT)
    assert generate_core.generate(tree) == 1
    assert generate_core.generate(tree, write=True) == 0
    assert generate_core.generate(tree) == 0
    (tree / DOT).rename(tree / "docs/prompts/dot/old-checklist.md")
    messages = []
    assert generate_core.generate(tree, write=True, report=messages.append) == 1
    assert "OBSOLETE docs/prompts/dot/old-checklist.md" in messages
    assert not (tree / DOT).exists()


def test_no_escape(tree, tmp_path):
    external = tmp_path / "outside.md"
    external.write_bytes(b"untouched")
    assert generate_core.generate(tree, write=True) == 0
    path = tree / DOT
    path.unlink()
    try:
        path.symlink_to(external)
    except OSError:
        pytest.skip("symlinks are unavailable")
    assert generate_core.generate(tree, write=True) == 2
    assert external.read_bytes() == b"untouched"


def test_case_alias_is_refused(tree):
    assert generate_core.generate(tree, write=True) == 0
    path = tree / DOT
    path.unlink()
    path.with_name("Checklist.md").write_bytes(b"untouched")
    assert generate_core.generate(tree, write=True) == 2
    assert not path.is_file() or path.read_bytes() == b"untouched"


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('source = "relay/checklist.md"', 'source = "../outside.md"'),
        ('targets = ["docs/prompts/dot/checklist.md"]', 'targets = ["unlisted.md"]'),
        ('id = "relay-checklist"', 'id = "relay-duties"'),
        ('section = "worker-format"', 'section = "reviewer"'),
    ],
)
def test_reject_invalid_index(tree, old, new):
    replace(tree, "shared_core/index.toml", old, new)
    assert generate_core.generate(tree, write=True) == 2
    assert not (tree / "AGENTS.md").exists()


def test_write_leaves_unrecognized_outputs_alone(tree):
    (tree / "CLAUDE.md").write_bytes(b"@AGENTS.md\n")
    assert generate_core.generate(tree, write=True) == 2
    assert not (tree / "AGENTS.md").exists()
    assert (tree / "CLAUDE.md").read_bytes() == b"@AGENTS.md\n"


def test_write_refuses_a_non_regular_output(tree):
    (tree / "CLAUDE.md").mkdir()
    assert generate_core.generate(tree, write=True) == 2
    assert not (tree / "AGENTS.md").exists()


def test_pilot_windows_size_and_guides(tree):
    outputs = shared_core.render_outputs(tree)
    guide = build_prompt.check_expertise(tree / "docs/learning/expertise/codex.md")
    build_prompt.check_expertise(tree / "docs/learning/expertise/reviewer.md")
    for path in shared_core.PILOT_PATHS:
        brief = outputs[path].data.decode("utf-8")
        prompt, key = build_prompt.build("codex", brief, [], [])
        assert not key
        assert prompt.count(guide.rstrip()) == 1
        prefix, suffix = "<host_facts>\n", "\n</host_facts>"
        facts = prefix + '\\"' * ((session_host.FACTS_LIMIT - len(prefix + suffix)) // 2) + suffix
        display = subprocess.list2cmdline(
            [
                *session_host.CODEX_EXEC,
                "--no-daemon",
                *session_host.ISOLATION_FLAGS,
                "--sandbox",
                "workspace-write",
                "-m",
                "gpt-6.2-sol",
                "-c",
                "model_reasoning_effort=medium",
                "-c",
                "projects={'/worktrees/codex'={trust_level='untrusted'}}",
                "-C",
                "/worktrees/codex",
                prompt + "\n" + facts,
            ]
        )
        assert len(display.encode("utf-16-le")) // 2 <= 24000


def test_pilot_length_includes_header(tree):
    source = "shared_core/commands/coder/start-session.md"
    initial = len(shared_core.render_outputs(tree)[shared_core.PILOT_PATHS[0]].data.decode())
    append(tree, source, "a" * (3499 - initial))
    assert len(shared_core.render_outputs(tree)[shared_core.PILOT_PATHS[0]].data.decode()) == 3499
    append(tree, source, "a")
    with pytest.raises(shared_core.CoreError, match="below 3,500 characters"):
        shared_core.render_outputs(tree)
