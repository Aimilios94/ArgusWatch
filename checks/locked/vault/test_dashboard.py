import io
import json
import os
import stat
import subprocess
import sys
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from json.scanner import py_make_scanner
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

import pytest

from scripts import session_tasks as tasks
from scripts import vault_sync as sync

NOW = datetime(2026, 12, 15, 22, 0, tzinfo=UTC)
GATE_LINE = "GATE PASS win=9/0/1 linux=8/0/2 ruff=ok newline=ok scope=ok locked=ok parity=ok"


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode("utf-8"))


def put_json(path, data):
    put(path, json.dumps(data, ensure_ascii=False))
    return path


def read(path):
    return path.read_bytes().decode("utf-8")


def git(path, *args):
    return (
        subprocess.check_output(
            [
                "git",
                "-C",
                str(path),
                "-c",
                "user.name=Local test",
                "-c",
                "user.email=local@example.invalid",
                "-c",
                "commit.gpgsign=false",
                *args,
            ],
            stderr=subprocess.PIPE,
        )
        .decode("ascii")
        .strip()
    )


def init(root):
    root.mkdir()
    git(root, "init", "-b", "master")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "core.eol", "lf")
    put(root / "master.md", "old master\n")
    git(root, "add", "master.md")
    git(root, "commit", "-m", "Base")


def merge(root, pr):
    git(root, "switch", "-c", f"feat/example-{pr}")
    git(root, "commit", "--allow-empty", "-m", f"Work on {pr}")
    git(root, "switch", "master")
    git(root, "merge", "--no-ff", f"feat/example-{pr}", "-m", f"Merge pull request #{pr} from owner/example")
    git(root, "update-ref", "refs/remotes/github/master", "HEAD")


def task(id_, text, state="todo", kind="planned", **match):
    return {"id": id_, "text": text, "state": state, "kind": kind, **match}


def session(*items, waiting=()):
    return {"session": "Lane 5", "tasks": list(items), "waiting": list(waiting)}


def node(id_, label, depends=(), kind="planned", status="todo", **match):
    return {"id": id_, "label": label, "depends": list(depends), "kind": kind, "status": status, **match}


@pytest.fixture
def checkout(tmp_path):
    root, vault = tmp_path / "trusted main", tmp_path / "temporary vault"
    init(root)
    git(
        tmp_path,
        "clone",
        "--origin",
        "github",
        "--no-hardlinks",
        "--config",
        "core.autocrlf=false",
        "--config",
        "core.eol=lf",
        str(root),
        str(vault),
    )
    git(vault, "checkout", "--detach", "refs/remotes/github/master")
    put(vault / ".git/info/exclude", "_live/\n_me/\n")
    put_json(root / "docs/roadmap.json", [node("first", "First")])
    git(root, "update-ref", "refs/remotes/github/master", "HEAD")
    return root, vault


@pytest.fixture
def frozen(monkeypatch):
    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW

    monkeypatch.setattr(sync, "datetime", FixedDateTime)
    monkeypatch.setattr(tasks, "datetime", FixedDateTime)


@pytest.mark.parametrize(
    "name", ["_live/Session.md", "_live/nested/usage.md", "Sessions/2026-12-15.md", "Roadmap.md", "_me/opened.json"]
)
def test_write_allowed(tmp_path, name):
    vault = tmp_path / "vault"
    target = vault / name
    assert sync.write(target, "⭐\n", vault=vault) is True
    assert target.read_bytes() == b"\xe2\xad\x90\n"
    assert sync.write(target, "⭐\n", vault=vault) is False


@pytest.mark.parametrize(
    "name",
    [
        ".obsidian/themes/a.css",
        ".obsidian/bookmarks.json",
        ".obsidian/app.json",
        ".obsidian/workspace.json",
        "Notes/x.md",
        "_live/../Notes/y.md",
        "../escape.md",
        "_me/other.json",
        ".git/info/exclude",
        "other.md",
    ],
)
def test_write_refused(tmp_path, name):
    vault = tmp_path / "vault"
    vault.mkdir()
    with pytest.raises(ValueError, match=r"^Vault write refused\.$"):
        sync.write(vault / name, "forbidden", vault=vault)
    assert list(vault.iterdir()) == []
    assert list(tmp_path.iterdir()) == [vault]


def test_absolute_outside_refused(tmp_path):
    vault = tmp_path / "vault"
    outside = tmp_path / "outside" / "target.md"
    with pytest.raises(ValueError, match=r"^Vault write refused\.$"):
        sync.write(outside, "forbidden", vault=vault)
    assert list(tmp_path.iterdir()) == []


def test_link_refused(tmp_path):
    vault = tmp_path / "vault"
    outside = tmp_path / "outside"
    outside.mkdir()
    vault.mkdir()
    link = vault / "_live"
    directory_link(link, outside)
    with pytest.raises(ValueError, match=r"^Vault write refused\.$"):
        sync.write(link / "injected.md", "forbidden", vault=vault)
    assert list(outside.iterdir()) == []
    assert list(vault.iterdir()) == [link]


def test_target_hardlink_refused(tmp_path):
    vault = tmp_path / "vault"
    vault.mkdir()
    outside = tmp_path / "original.md"
    put(outside, "outside\n")
    target = vault / "Roadmap.md"
    os.link(outside, target)
    with pytest.raises(ValueError, match=r"^Vault write refused\.$"):
        sync.write(target, "forbidden", vault=vault)
    assert target.read_bytes() == outside.read_bytes() == b"outside\n"


def test_workspace_cutoff_and_notes_never_accessed(checkout, monkeypatch):
    root, vault = checkout
    book = vault / ".obsidian/workspace.json"
    put_json(book, {"lastOpenFiles": ["Notes/private.md", "docs/STATUS.md"]})
    put(vault / "Notes/private.md", "private\n")
    seen = []

    def spy(original):
        def checked(path, *args, **kwargs):
            path = Path(path)
            assert not path.is_relative_to(vault / "Notes")
            if path == book:
                seen.append(path)
            return original(path, *args, **kwargs)

        return checked

    monkeypatch.setattr(Path, "open", spy(Path.open))
    monkeypatch.setattr(Path, "iterdir", spy(Path.iterdir))
    monkeypatch.setattr(os, "scandir", spy(os.scandir))
    monkeypatch.setattr(os, "listdir", spy(os.listdir))
    assert sync.note_opened(vault, datetime(2026, 12, 21, tzinfo=UTC)) is True
    exact = {"since": "2026-12-21", "last_seen": {"docs/STATUS.md": "2026-12-21"}}
    assert json.loads(read(vault / "_me/opened.json")) == exact
    assert sync.note_opened(vault, datetime(2026, 12, 22, tzinfo=UTC)) is False
    assert seen == [book]
    assert json.loads(read(vault / "_me/opened.json")) == exact
    sync.render(vault, root, root, root / "usage.json", NOW)
    with pytest.raises(ValueError, match=r"^Vault write refused\.$"):
        sync.write(book, "forbidden", vault=vault, setup=True)
    assert json.loads(read(book)) == {"lastOpenFiles": ["Notes/private.md", "docs/STATUS.md"]}


def test_fetch_checks_out_only_on_ref_change(checkout, monkeypatch):
    root, vault = checkout
    real = tasks.git
    commands = []

    def tracked(path, *args, **kwargs):
        commands.append(args[0])
        return real(path, *args, **kwargs)

    monkeypatch.setattr(tasks, "git", tracked)
    assert sync.pull(vault) is True
    assert commands == ["fetch", "rev-parse", "rev-parse"]
    put(root / "master.md", "new master\n")
    git(root, "commit", "-am", "New pages")
    commands.clear()
    assert sync.pull(vault) is True
    assert commands == ["fetch", "rev-parse", "rev-parse", "checkout"]
    assert git(vault, "rev-parse", "HEAD") == git(root, "rev-parse", "HEAD")
    assert read(vault / "master.md") == "new master\n"
    with pytest.raises(subprocess.CalledProcessError) as error:
        git(vault, "symbolic-ref", "-q", "HEAD")
    assert error.value.returncode == 1


def test_failed_fetch_preserves_pages_and_marks_failure(checkout, frozen, capsys):
    root, vault = checkout
    args = ["--vault", str(vault), "--main-root", str(root)]
    assert sync.main(args) == 0
    names = ["master.md", "_live/Next.md", "Roadmap.md", "_live/Session.md", "_live/usage.md"]
    old = {name: read(vault / name) for name in names}
    head = git(vault, "rev-parse", "HEAD")
    git(vault, "remote", "set-url", "github", str(vault / "nonexistent"))
    assert sync.main(args) == 1
    assert capsys.readouterr().err == "vault update FAILED\n"
    assert git(vault, "rev-parse", "HEAD") == head
    for name in names[:3]:
        assert read(vault / name) == old[name]
    assert read(vault / names[3]) == old[names[3]].rstrip() + "\n\nvault update FAILED.\n"
    assert read(vault / names[4]) == old[names[4]].replace("vault update ok.", "vault update FAILED.")
    updates = [json.loads(row) for row in read(root / "runs/vault/updates.jsonl").splitlines()]
    assert [(row["ok"], row["changed"]) for row in updates] == [(True, True), (False, True)]
    assert sync.main(args) == 1
    last = json.loads(read(root / "runs/vault/updates.jsonl").splitlines()[-1])
    assert (last["ok"], last["changed"]) == (False, False)


def test_session_rendering_and_alarm_rows(checkout):
    root, _ = checkout
    data = session(
        task(1, "Closed", "done"),
        task(2, "In progress", "current"),
        task(3, "Side task", kind="extra"),
        waiting=["Approve next task", "merge PR #81"],
    )
    page = sync.session_page(data, ["merge PR #81"], sync.alarms(root), None, NOW)
    assert page.splitlines()[:16] == [
        "# Lane 5 · updated 22:00 UTC",
        "",
        "- [x] Closed",
        "- [ ] In progress **current**",
        "- [ ] Side task **⭐ extra**",
        "",
        "## Waiting for owner",
        "",
        "- Approve next task",
        "- merge PR #81",
        "",
        "## Alarms",
        "",
        "Alarms: unknown",
        "",
        "## Usage",
    ]
    assert "| Claude | 5-hour | unknown | unknown | amber | unknown |\n" in page
    assert "| Codex | weekly | unknown | unknown | amber | unknown |\n" in page
    put(
        root / "docs/learning/alarms.md",
        "Intro\n| Date | Alarm | Subject | Message |\n|------|-------|---------|---------|\n"
        + "".join(f"| 2026-12-{day:02d} | alarm | item | message |\n" for day in range(1, 7)),
    )
    assert sync.alarms(root) == [
        "Alarms: 6",
        *[rf"- \| 2026-12-{day:02d} \| alarm \| item \| message \|" for day in (6, 5, 4, 3, 2)],
    ]


def test_tick_all_four_event_sources_and_merge_wait(checkout):
    root, _ = checkout
    merge(root, 81)
    git(root, "branch", "feat/gated")
    git(root, "branch", "feat/reviewed")
    git(root, "switch", "feat/reviewed")
    git(root, "commit", "--allow-empty", "-m", "Reviewed head")
    git(root, "switch", "master")
    gated, reviewed = (git(root, "rev-parse", branch) for branch in ("feat/gated", "feat/reviewed"))
    gate = root / "runs/host" / gated / "full_gate.json"
    review = root / "runs/host" / reviewed / "review.json"
    put_json(gate, {"commit": gated, "line": GATE_LINE})
    put_json(review, {"commit": reviewed, "completed": True, "clean": True})
    run_id = "1" * 32
    run = root / "runs/task-launcher" / run_id
    put_json(run / "state.json", {"run_id": run_id, "status": "completed"})
    put(run / "summary.md", "Finished summary\n")
    path = put_json(
        root / "runs/session/tasks.json",
        session(
            task(1, "Merge", pr=81),
            task(2, "Gate", branch="feat/gated", gate=True, pr=82),
            task(3, "Review", branch="feat/reviewed", review=True),
            task(4, "Codex", codex_run=run_id),
            task(5, "Manual"),
        ),
    )
    merged = tasks.merged_prs(root)
    assert merged == {81}
    data, automatic = tasks.tick(root, root, merged)
    assert [item["state"] for item in data["tasks"]] == ["done", "done", "done", "done", "todo"]
    assert automatic == ["merge PR #82"]
    assert json.loads(read(path)) == data
    assert data["waiting"] == []
    merge(root, 82)
    assert tasks.tick(root, root, tasks.merged_prs(root))[1] == []


def test_tick_ignores_stale_or_unfinished_events(checkout):
    root, _ = checkout
    git(root, "switch", "-c", "feat/moving")
    old = git(root, "rev-parse", "HEAD")
    put_json(root / "runs/host" / old / "full_gate.json", {"commit": old, "line": GATE_LINE})
    git(root, "commit", "--allow-empty", "-m", "Moved head")
    head = git(root, "rev-parse", "HEAD")
    put_json(root / "runs/host" / head / "review.json", {"commit": old, "completed": True, "clean": True})
    git(root, "commit", "--allow-empty", "-m", "Merge pull request #71 from owner/forged-subject")
    git(root, "update-ref", "refs/remotes/github/master", "HEAD")
    run_id = "2" * 32
    run = root / "runs/task-launcher" / run_id
    put_json(run / "state.json", {"run_id": run_id, "status": "exited"})
    put(run / "summary.md", "Unaccepted summary\n")
    put_json(
        root / "runs/session/tasks.json",
        session(
            task(1, "Merge", pr=71),
            task(2, "Gate", branch="feat/moving", gate=True, pr=72),
            task(3, "Review", branch="feat/moving", review=True),
            task(4, "Codex", codex_run=run_id),
        ),
    )
    assert tasks.merged_prs(root) == set()
    data, automatic = tasks.tick(root, root, set())
    assert [item["state"] for item in data["tasks"]] == ["todo", "todo", "todo", "todo"]
    assert automatic == []


def test_cli_manual_edits_show_and_tick(checkout, capsys):
    root, _ = checkout
    args = ["--main-root", str(root)]
    input_file = put_json(root / "input.json", session(task(1, "First", "current"), task(7, "Second")))
    for command in (
        ["start", "--file", str(input_file)],
        ["now", "7"],
        ["done", "1"],
        ["extra", "Bonus"],
        ["wait", "My question"],
        ["clear"],
        ["wait", "Approve"],
        ["show"],
    ):
        assert tasks.main([*args, *command]) == 0
    expected = session(
        task(1, "First", "done"), task(7, "Second", "current"), task(8, "Bonus", kind="extra"), waiting=["Approve"]
    )
    assert json.loads(capsys.readouterr().out) == expected
    assert tasks.main([*args, "tick"]) == 0
    assert json.loads(capsys.readouterr().out) == expected
    assert tasks.main([*args, "done", "99"]) == 1
    assert capsys.readouterr().err == "Unknown task ID.\n"
    assert json.loads(read(root / "runs/session/tasks.json")) == expected


def test_close_replaces_same_date_and_renders_next(checkout, frozen):
    root, vault = checkout
    args = ["--main-root", str(root)]
    render = ["--vault", str(vault), *args]
    assert sync.main(render) == 0
    assert read(vault / "_live/Next.md") == "# Next session\n\nnot set\n"
    assert not (vault / "Sessions").exists()
    data = {
        "done": ["Dashboard"],
        "findings": ["One finding"],
        "lessons": ["One lesson"],
        "harness_changes": ["New page"],
        "next_session": "PR 4",
        "owner_minutes": 5,
        "next_asks": 3,
    }
    path = put_json(root / "input.json", data)
    assert tasks.main([*args, "close", "--file", str(path)]) == 0
    assert sync.main(render) == 0
    page = vault / "Sessions/2026-12-15.md"
    exact = (
        "# 2026-12-15\n\n## Done\n\n- Dashboard\n\n## Findings\n\n- One finding\n"
        "\n## Lessons\n\n- One lesson\n\n## Harness changes\n\n- New page\n"
        "\nNext session: PR 4\nOwner minutes: 5\nWhat's next asks: 3\n"
    )
    assert read(page) == exact
    assert read(vault / "_live/Next.md") == "# Next session\n\nPR 4\n"
    data.update(next_session="PR 4 again", next_asks=0)
    put_json(path, data)
    assert tasks.main([*args, "close", "--file", str(path)]) == 0
    assert sync.main(render) == 0
    assert read(page) == exact.replace("PR 4", "PR 4 again").replace("asks: 3", "asks: 0")
    assert read(vault / "_live/Next.md") == "# Next session\n\nPR 4 again\n"
    assert list(page.parent.iterdir()) == [page]
    closed = root / "runs/session/closed"
    assert [item.name for item in closed.iterdir()] == ["2026-12-15.json"]
    assert json.loads(read(closed / "2026-12-15.json")) == data


def test_roadmap_mermaid_merge_and_manual_current(checkout):
    root, vault = checkout
    merge(root, 81)
    data = [
        node("ready", 'Review "A" #1 <tag> & code `x`', ["first"]),
        node("another", "Another"),
        node("first", "Merged", pr=81),
        node("extra-node", "Vault", ["ready"], kind="extra"),
    ]
    put_json(root / "docs/roadmap.json", data)
    assert sync.main(["--vault", str(vault), "--main-root", str(root)]) == 0
    expected = (
        "# Roadmap\n\n```mermaid\nflowchart TD\n"
        "  classDef done fill:#d1fae5,stroke:#047857,color:#111827\n"
        "  classDef current fill:#fef3c7,stroke:#b45309,color:#111827\n"
        "  classDef todo fill:#f3f4f6,stroke:#6b7280,color:#111827\n"
        '  n_ready["Review #34;A#34; #35;1 #60;tag#62; #38; code #96;x#96;"]:::current\n'
        '  n_another["Another"]:::todo\n'
        '  n_first["Merged"]:::done\n'
        '  n_extra-node["⭐ extra Vault"]:::todo\n'
        "  n_first --> n_ready\n  n_ready --> n_extra-node\n```\n"
    )
    assert read(vault / "Roadmap.md") == expected
    data[3]["status"] = "current"
    assert sync.roadmap_page(data, {81}) == expected.replace("]:::current", "]:::todo").replace(
        'Vault"]:::todo', 'Vault"]:::current'
    )


@pytest.mark.parametrize(
    ("data", "message"),
    [
        ([node("one", "One", ["two"]), node("two", "Two", ["one"])], "Roadmap dependency cycle."),
        ([node("one", "One", ["unknown"])], "Unknown roadmap dependency."),
    ],
)
def test_invalid_roadmap_refused(data, message):
    with pytest.raises(ValueError) as error:
        sync.roadmap_page(data, set())
    assert str(error.value) == message


def test_updates_fields_and_cap(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    path = root / "runs/vault/updates.jsonl"
    for index in range(3):
        at = NOW + timedelta(minutes=[0, 7, 9][index])
        sync.log_update(root, at, index != 2, 1.23456, index == 0)
    rows = read(path).splitlines()
    assert [json.loads(line) for line in rows] == [
        {"at": "2026-12-15T22:00:00+00:00", "ok": True, "seconds": 1.235, "changed": True, "largest_gap_minutes": 0.0},
        {"at": "2026-12-15T22:07:00+00:00", "ok": True, "seconds": 1.235, "changed": False, "largest_gap_minutes": 7.0},
        {
            "at": "2026-12-15T22:09:00+00:00",
            "ok": False,
            "seconds": 1.235,
            "changed": False,
            "largest_gap_minutes": 7.0,
        },
    ]
    first = "\n".join([rows[0], *[rows[1]] * 1997, rows[2]]) + "\n"
    put(path, first)
    sync.log_update(root, NOW + timedelta(minutes=10), True, 0, False)
    last = '{"at": "2026-12-15T22:10:00+00:00", "ok": true, "seconds": 0, "changed": false, "largest_gap_minutes": 7.0}'
    assert read(path) == first + last + "\n"
    sync.log_update(root, NOW + timedelta(minutes=20), True, 0, False)
    expected_next = last.replace("T22:10:", "T22:20:").replace("7.0", "10.0")
    assert read(path) == first.split("\n", 1)[1] + last + "\n" + expected_next + "\n"
    assert len(read(path).splitlines()) == 2000


@pytest.mark.parametrize(("size", "result"), [(60, 0), (61, 1)])
def test_task_text_boundary(tmp_path, capsys, size, result):
    path = put_json(tmp_path / "input.json", session(task(1, "é" * size)))
    assert tasks.main(["--main-root", str(tmp_path), "start", "--file", str(path)]) == result
    saved = tmp_path / "runs/session/tasks.json"
    if result == 0:
        assert json.loads(read(saved))["tasks"][0]["text"] == "é" * 60
    else:
        assert capsys.readouterr().err == "Invalid text.\n"
        assert not saved.exists()


@pytest.mark.parametrize(("count", "result"), [(40, 0), (41, 1)])
def test_task_count_boundary(tmp_path, capsys, count, result):
    path = put_json(tmp_path / "input.json", session(*(task(i, f"Task {i}") for i in range(1, count + 1))))
    assert tasks.main(["--main-root", str(tmp_path), "start", "--file", str(path)]) == result
    saved = tmp_path / "runs/session/tasks.json"
    if result == 0:
        assert [row["id"] for row in json.loads(read(saved))["tasks"]] == list(range(1, 41))
    else:
        assert capsys.readouterr().err == "Invalid session.\n"
        assert not saved.exists()


@pytest.mark.parametrize(("size", "result"), [(65536, 0), (65537, 1)])
def test_file_size_boundary(tmp_path, capsys, size, result):
    path = tmp_path / "input.json"
    body = json.dumps(session(task(1, "Read this")))
    put(path, body.ljust(size))
    assert path.stat().st_size == size
    assert tasks.main(["--main-root", str(tmp_path), "start", "--file", str(path)]) == result
    saved = tmp_path / "runs/session/tasks.json"
    if result == 0:
        assert json.loads(read(saved)) == session(task(1, "Read this"))
    else:
        assert capsys.readouterr().err == "JSON file exceeds 64 KiB.\n"
        assert not saved.exists()


def test_setup_excludes_and_bookmarks_are_idempotent(checkout, frozen):
    root, vault = checkout
    args = ["--vault", str(vault), "--main-root", str(root), "--setup"]
    assert sync.main(args) == 0
    bookmarks = vault / ".obsidian/bookmarks.json"
    assert [item["path"] for item in json.loads(read(bookmarks))["items"]] == [
        "docs/STATUS.md",
        "_live/usage.md",
        "docs/learning/routing.md",
        "docs/USAGE.md",
        "docs/learning/process.md",
        "docs/learning/findings.md",
    ]
    exclude = vault / ".git/info/exclude"
    expected = b"_live/\n_me/\nSessions/\nRoadmap.md\n"
    assert exclude.read_bytes() == expected
    put(bookmarks, '{"items": ["owner bookmark"]}\n')
    assert sync.main(args) == 0
    assert exclude.read_bytes() == expected
    assert bookmarks.read_bytes() == b'{"items": ["owner bookmark"]}\n'
    assert git(vault, "status", "--short", "--", "Sessions", "Roadmap.md") == ""


def test_explicit_usage_file_reuses_same_table(checkout, frozen):
    root, vault = checkout
    usage = put_json(
        root / "temp-usage.json",
        {
            "codex": {
                "read_at": "2026-12-15T21:59:00Z",
                "five_hour": {
                    "used_percentage": 73,
                    "resets_at": "2026-12-15T22:30:00Z",
                },
            }
        },
    )
    assert sync.main(["--vault", str(vault), "--main-root", str(root), "--usage-file", str(usage)]) == 0
    expected = "| Codex | 5-hour | 73% | 2026-12-15T22:30:00Z | amber | 2026-12-15T21:59:00Z |"
    for filename in ("_live/Session.md", "_live/usage.md"):
        assert [line for line in read(vault / filename).splitlines() if line.startswith("| Codex | 5-hour")] == [
            expected
        ]


@pytest.mark.parametrize(
    ("field", "count", "result"),
    [
        ("waiting", 40, 0),
        ("waiting", 41, 1),
        ("findings", 40, 0),
        ("findings", 41, 1),
    ],
)
def test_text_list_boundary(tmp_path, capsys, frozen, field, count, result):
    items = [f"Item {i}" for i in range(count)]
    if field == "waiting":
        data = session(waiting=items)
        command = "start"
        saved = tmp_path / "runs/session/tasks.json"
    else:
        data = {
            "done": [],
            "findings": items,
            "lessons": [],
            "harness_changes": [],
            "next_session": "PR 4",
            "owner_minutes": 5,
            "next_asks": 3,
        }
        command = "close"
        saved = tmp_path / "runs/session/closed/2026-12-15.json"
    path = put_json(tmp_path / "input.json", data)
    assert tasks.main(["--main-root", str(tmp_path), command, "--file", str(path)]) == result
    if result == 0:
        assert json.loads(read(saved))[field] == [f"Item {i}" for i in range(40)]
    else:
        assert capsys.readouterr().err == "Invalid list.\n"
        assert not saved.exists()


def test_session_and_log_refuse_linked_runs(tmp_path, capsys):
    root = tmp_path / "root"
    outside = tmp_path / "outside"
    root.mkdir()
    outside.mkdir()
    link = root / "runs"
    directory_link(link, outside)
    path = put_json(root / "input.json", session(task(1, "Safe")))
    assert tasks.main(["--main-root", str(root), "start", "--file", str(path)]) == 1
    assert capsys.readouterr().err == "Unsafe path.\n"
    with pytest.raises(ValueError, match=r"^Unsafe path\.$"):
        sync.log_update(root, NOW, True, 0, False)
    assert list(outside.iterdir()) == []


def test_save_compact_byte_limit(tmp_path):
    path = tmp_path / "runs/state.json"
    tasks.save(tmp_path, path, {"payload": "x" * 65522})
    expected = b'{"payload":"' + b"x" * 65522 + b'"}'
    assert path.read_bytes() == expected
    assert path.stat().st_size == 65536
    with pytest.raises(tasks.Refused) as error:
        tasks.save(tmp_path, path, {"payload": "x" * 65523})
    assert str(error.value) == "JSON file exceeds 64 KiB."
    assert path.read_bytes() == expected


def test_save_pretty_json(tmp_path):
    path = tmp_path / "runs/state.json"
    tasks.save(tmp_path, path, {"a": 1})
    assert path.read_bytes() == b'{\n  "a": 1\n}\n'


def test_save_refuses_path_outside_runs(tmp_path):
    path = tmp_path / "outside.json"
    with pytest.raises(tasks.Refused) as error:
        tasks.save(tmp_path, path, {"a": 1})
    assert str(error.value) == "Unsafe path."
    assert not path.exists()


# Accepted equivalent mutations #12 and #157 still reject ".." via the trailing-dot guard.
@pytest.mark.parametrize("name", ["note:bad.md", "note.", "note ", "NUL"])
def test_plain_refuses_unsafe_path_components(tmp_path, monkeypatch, name):
    if name == "NUL":
        monkeypatch.setattr(tasks, "Path", PureWindowsPath)
    with pytest.raises(tasks.Refused) as error:
        tasks.plain(tmp_path, tmp_path / name)
    assert str(error.value) == "Unsafe path."


def file_link(link, target):
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        link.symlink_to(target)
    except OSError as error:
        if os.name == "nt" and error.winerror == 1314:
            pytest.skip("Windows requires permission to create fixture file symlinks")
        raise


def directory_link(link, target):
    if os.name == "nt":
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)
    else:
        link.symlink_to(target, target_is_directory=True)


def test_write_refuses_windows_reparse_attribute(tmp_path, monkeypatch):
    target = tmp_path / "Roadmap.md"
    real_lstat = Path.lstat
    writes = []

    def lstat(path):
        if path == target:
            return SimpleNamespace(
                st_mode=stat.S_IFREG, st_nlink=1, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT
            )
        return real_lstat(path)

    monkeypatch.setattr(Path, "lstat", lstat)
    monkeypatch.setattr(tasks, "atomic_write", lambda *args, **kwargs: writes.append((args, kwargs)))
    with pytest.raises(tasks.Refused) as error:
        sync.write(target, "body", vault=tmp_path)
    assert str(error.value) == "Vault write refused."
    assert writes == []


def test_write_refuses_vault_beneath_linked_parent(tmp_path):
    vault = tmp_path / "real/vault"
    vault.mkdir(parents=True)
    alias = tmp_path / "alias"
    directory_link(alias, vault.parent)
    with pytest.raises(tasks.Refused) as error:
        sync.write(alias / "vault/Roadmap.md", "body", vault=alias / "vault")
    assert str(error.value) == "Vault write refused."
    assert list(vault.iterdir()) == []


def test_markdown_escapes_html_and_brackets():
    assert sync.markdown("<b>A & B</b> [x]") == r"&lt;b&gt;A &amp; B&lt;/b&gt; \[x\]"


def test_vault_read_json_handles_decoder_recursion_error(tmp_path, monkeypatch):
    # Accelerated JSON decoders have different nesting limits across Python builds.
    decoder = json.JSONDecoder()
    decoder.scan_once = py_make_scanner(decoder)
    monkeypatch.setattr(sync, "json", SimpleNamespace(loads=decoder.decode))
    path = tmp_path / "input.json"
    path.write_bytes(b"[" * 4096 + b"0" + b"]" * 4096)
    assert sync.read_json(path) is None


def test_vault_read_json_handles_malformed_input(tmp_path):
    path = tmp_path / "input.json"
    path.write_bytes(b"{")
    assert sync.read_json(path) is None


@pytest.mark.parametrize(
    "name",
    [".obsidian/workspace.json", "_me/opened.json", ".git/info/exclude", "docs/learning/alarms.md"],
)
def test_vault_inputs_refused_before_reading_links(tmp_path, monkeypatch, name):
    vault = tmp_path / "vault"
    target = tmp_path / "outside"
    link = vault / name
    body = {
        ".obsidian/workspace.json": b'{"lastOpenFiles":["docs/STATUS.md"]}',
        "_me/opened.json": b'{"since":"old","last_seen":{}}',
        ".git/info/exclude": b"Sessions/\nRoadmap.md\n",
        "docs/learning/alarms.md": b"| 2026-12-15 | alarm | item | message |\n",
    }[name]
    target.write_bytes(body)
    if name == "_me/opened.json":
        put_json(vault / ".obsidian/workspace.json", {"lastOpenFiles": ["docs/STATUS.md"]})
    file_link(link, target)

    reads = []
    real_open = Path.open
    real_read_json = sync.read_json

    def track_open(path, *args, **kwargs):
        if path == link:
            reads.append(path)
        return real_open(path, *args, **kwargs)

    def track_json(path):
        if path == link:
            reads.append(path)
        return real_read_json(path)

    monkeypatch.setattr(Path, "open", track_open)
    monkeypatch.setattr(sync, "read_json", track_json)
    with pytest.raises(tasks.Refused) as error:
        if name == ".git/info/exclude":
            sync.setup(vault)
        elif name == "docs/learning/alarms.md":
            sync.alarms(vault)
        else:
            sync.note_opened(vault, datetime(2026, 12, 21, tzinfo=UTC))
    assert str(error.value) == "Unsafe path."
    assert reads == []


def test_opened_state_repairs_invalid_history_and_writes_final_lf(tmp_path):
    put_json(tmp_path / ".obsidian/workspace.json", {"lastOpenFiles": ["docs/STATUS.md"]})
    path = put_json(tmp_path / "_me/opened.json", {"since": "old", "last_seen": []})
    assert sync.note_opened(tmp_path, datetime(2026, 12, 21, tzinfo=UTC)) is True
    assert json.loads(path.read_bytes()) == {"since": "2026-12-21", "last_seen": {"docs/STATUS.md": "2026-12-21"}}
    assert (
        path.read_bytes()
        == b'{\n  "since": "2026-12-21",\n  "last_seen": {\n    "docs/STATUS.md": "2026-12-21"\n  }\n}\n'
    )


def test_opened_state_preserves_previous_visits(tmp_path):
    put_json(tmp_path / ".obsidian/workspace.json", {"lastOpenFiles": ["docs/STATUS.md"]})
    path = put_json(tmp_path / "_me/opened.json", {"since": "2026-12-01", "last_seen": {"docs/USAGE.md": "2026-12-10"}})
    assert sync.note_opened(tmp_path, datetime(2026, 12, 21, tzinfo=UTC)) is True
    assert json.loads(path.read_bytes()) == {
        "since": "2026-12-01",
        "last_seen": {"docs/USAGE.md": "2026-12-10", "docs/STATUS.md": "2026-12-21"},
    }


def test_existing_bookmarks_bypass_atomic_write(tmp_path, monkeypatch):
    path = tmp_path / ".obsidian/bookmarks.json"
    put(path, "owner\n")
    writes = []
    monkeypatch.setattr(tasks, "atomic_write", lambda *args, **kwargs: writes.append((args, kwargs)))
    assert sync.write(path, "generated\n", vault=tmp_path, setup=True) is False
    assert writes == []
    assert path.read_bytes() == b"owner\n"


def test_bookmarks_preserve_owner_file_created_during_write(tmp_path, monkeypatch):
    path = tmp_path / ".obsidian/bookmarks.json"
    path.parent.mkdir()
    real_link = os.link
    destinations = []

    def race(source, destination):
        destinations.append(destination)
        destination.write_bytes(b"owner\n")
        real_link(source, destination)

    monkeypatch.setattr(tasks.os, "link", race)
    assert sync.write(path, "generated\n", vault=tmp_path, setup=True) is False
    assert destinations == [path]
    assert path.read_bytes() == b"owner\n"


def test_setup_separates_unterminated_exclude_entry(tmp_path):
    path = tmp_path / ".git/info/exclude"
    put(path, "_live/")
    sync.setup(tmp_path)
    assert path.read_bytes() == b"_live/\nSessions/\nRoadmap.md\n"


def test_setup_records_bookmark_type_and_timestamp(tmp_path, monkeypatch):
    monkeypatch.setattr(sync, "time", SimpleNamespace(time=lambda: 123.5))
    assert sync.setup(tmp_path) is True
    assert json.loads(read(tmp_path / ".obsidian/bookmarks.json")) == {
        "items": [
            {"type": "file", "ctime": 123500, "path": name}
            for name in (
                "docs/STATUS.md",
                "_live/usage.md",
                "docs/learning/routing.md",
                "docs/USAGE.md",
                "docs/learning/process.md",
                "docs/learning/findings.md",
            )
        ]
    }


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ([node("finished", "Finished", status="done")], ['  n_finished["Finished"]:::done']),
        (
            [node("blocked", "Blocked", ["ready"]), node("ready", "Ready")],
            ['  n_blocked["Blocked"]:::todo', '  n_ready["Ready"]:::current'],
        ),
    ],
)
def test_roadmap_done_and_ready_nodes(data, expected):
    assert [
        line for line in sync.roadmap_page(data, set()).splitlines() if line.startswith("  n_") and "[" in line
    ] == expected


_ROADMAP_NODE = node("n", "One")


@pytest.mark.parametrize(
    "data",
    [
        pytest.param({}, id="mapping"),
        pytest.param([None], id="non-node"),
        pytest.param([{"id": "n", "depends": [], "kind": "planned", "status": "todo"}], id="missing-label"),
        pytest.param([dict(_ROADMAP_NODE, extra_field=0)], id="extra-field"),
        pytest.param([dict(_ROADMAP_NODE, id="bad id")], id="invalid-id"),
        pytest.param([_ROADMAP_NODE, node("n", "Two")], id="duplicate-id"),
        pytest.param([dict(_ROADMAP_NODE, depends="n")], id="depends-string"),
        pytest.param([dict(_ROADMAP_NODE, depends=[7])], id="depends-number"),
        pytest.param([dict(_ROADMAP_NODE, kind="unexpected")], id="invalid-kind"),
        pytest.param([dict(_ROADMAP_NODE, status="unexpected")], id="invalid-status"),
        pytest.param([dict(_ROADMAP_NODE, pr=0)], id="invalid-pr"),
    ],
)
def test_roadmap_refuses_invalid_schema(data):
    with pytest.raises(tasks.Refused) as error:
        sync.roadmap_page(data, set())
    assert str(error.value) == "Invalid roadmap."


def test_roadmap_refuses_multiline_label():
    with pytest.raises(tasks.Refused) as error:
        sync.roadmap_page([node("n", "bad\nlabel")], set())
    assert str(error.value) == "Invalid text."


def closeout(**changes):
    return {
        "done": [],
        "findings": [],
        "lessons": [],
        "harness_changes": [],
        "next_session": "PR 4",
        "owner_minutes": 0,
        "next_asks": 0,
        **changes,
    }


def vault_args(root, vault):
    return ["--vault", str(vault), "--main-root", str(root)]


def test_cli_escapes_next_session(checkout, frozen):
    root, vault = checkout
    path = put_json(root / "input.json", closeout(next_session="<b>PR & work</b> [x]"))
    assert tasks.main(["--main-root", str(root), "close", "--file", str(path)]) == 0
    assert sync.main(vault_args(root, vault)) == 0
    assert read(vault / "_live/Next.md") == "# Next session\n\n" + r"&lt;b&gt;PR &amp; work&lt;/b&gt; \[x\]" + "\n"


def test_cli_preflights_every_page_before_writing(checkout, frozen):
    root, vault = checkout
    assert sync.main(vault_args(root, vault)) == 0
    path = put_json(root / "input.json", closeout(next_session="new"))
    assert tasks.main(["--main-root", str(root), "close", "--file", str(path)]) == 0
    outside = root / "outside.md"
    put(outside, "outside\n")
    roadmap = vault / "Roadmap.md"
    roadmap.unlink()
    file_link(roadmap, outside)
    assert sync.main(vault_args(root, vault)) == 1
    assert (vault / "_live/Next.md").read_bytes() == b"# Next session\n\nnot set\n"
    assert outside.read_bytes() == b"outside\n"


@pytest.mark.parametrize("inside", ["trusted", "usage"])
def test_cli_refuses_trusted_inputs_inside_the_vault(tmp_path, monkeypatch, capsys, inside):
    vault = tmp_path / "vault"
    root = (vault if inside == "trusted" else tmp_path) / "trusted"
    usage = (vault if inside == "usage" else tmp_path) / "usage.json"
    pulls = []
    monkeypatch.setattr(sync, "pull", lambda path: pulls.append(path) or False)
    assert sync.main([*vault_args(root, vault), "--usage-file", str(usage)]) == 1
    assert capsys.readouterr().err == "vault update FAILED\n"
    assert pulls == []


def test_cli_without_setup_updates_opened_state_only(checkout, frozen):
    root, vault = checkout
    put_json(vault / ".obsidian/workspace.json", {"lastOpenFiles": ["docs/STATUS.md"]})
    assert sync.main(vault_args(root, vault)) == 0
    assert not (vault / ".obsidian/bookmarks.json").exists()
    assert (vault / ".git/info/exclude").read_bytes() == b"_live/\n_me/\n"
    assert json.loads(read(vault / "_me/opened.json")) == {
        "since": "2026-12-15",
        "last_seen": {"docs/STATUS.md": "2026-12-15"},
    }


@pytest.fixture
def gated_branch(checkout):
    root, vault = checkout
    branch_root = root.parent / "branch checkout"
    init(branch_root)
    git(branch_root, "branch", "feat/gated")
    head = git(branch_root, "rev-parse", "feat/gated")
    put_json(root / "runs/host" / head / "full_gate.json", {"commit": head, "line": GATE_LINE})
    path = put_json(root / "runs/session/tasks.json", session(task(1, "Gate", branch="feat/gated", gate=True)))
    return root, vault, branch_root, path


@pytest.mark.parametrize("entry_point", ["vault", "tasks"])
@pytest.mark.parametrize("explicit_branch_root", [True, False], ids=["branch-root", "trusted-root"])
def test_cli_branch_root_selection(gated_branch, monkeypatch, entry_point, explicit_branch_root):
    root, vault, branch_root, path = gated_branch
    monkeypatch.setattr(tasks, "BRANCH_ROOT", root.parent / "missing branch checkout")
    if explicit_branch_root:
        options = ["--branch-root", str(branch_root)]
    else:
        git(root, "branch", "feat/gated")
        head = git(root, "rev-parse", "feat/gated")
        put_json(root / "runs/host" / head / "full_gate.json", {"commit": head, "line": GATE_LINE})
        options = []
    if entry_point == "vault":
        assert sync.main([*vault_args(root, vault), *options]) == 0
    else:
        assert tasks.main(["--main-root", str(root), *options, "tick"]) == 0
    assert json.loads(read(path))["tasks"][0]["state"] == "done"


def test_tick_reads_branch_tip_from_separate_root(gated_branch):
    root, _, branch_root, _ = gated_branch
    data, automatic = tasks.tick(root, branch_root, set())
    assert data["tasks"][0]["state"] == "done"
    assert automatic == []


def test_render_requires_merge_history(checkout, monkeypatch):
    root, vault = checkout
    ticks = []
    monkeypatch.setattr(tasks, "merged_prs", lambda path: None)
    monkeypatch.setattr(tasks, "tick", lambda *args: ticks.append(args) or (session(), []))
    with pytest.raises(tasks.Refused) as error:
        sync.render(vault, root, root, root / "usage.json", NOW)
    assert str(error.value) == "Merge history unavailable."
    assert ticks == []


USAGE_TABLE = (
    "**Mode:** tight: Claude, Codex\n"
    "\n"
    "| Model | Window | Used | Resets (UTC) | Colour | Read (UTC) |\n"
    "|---|---|---|---|---|---|\n"
    "| Claude | 5-hour | unknown | unknown | amber | unknown |\n"
    "| Claude | weekly | unknown | unknown | amber | unknown |\n"
    "| Codex | 5-hour | unknown | unknown | amber | unknown |\n"
    "| Codex | weekly | unknown | unknown | amber | unknown |\n"
)


@pytest.mark.parametrize(("pulled", "status"), [(True, "ok"), (False, "FAILED")])
def test_usage_page_snapshot(pulled, status):
    assert sync.usage_page(None, pulled, NOW) == (
        "# Usage now\n\n"
        + USAGE_TABLE
        + "\nMistral and paid credits are not in this file (screenshots only) and not part of the mode.\n"
        + f"Page written 2026-12-15 22:00 UTC; vault update {status}.\n"
    )


def test_empty_session_snapshot():
    assert sync.session_page(session(), [], ["Alarms: unknown"], None, NOW) == (
        "# Lane 5 · updated 22:00 UTC\n\n\n## Waiting for owner\n\n- None\n\n"
        "## Alarms\n\nAlarms: unknown\n\n## Usage\n\n" + USAGE_TABLE
    )


def test_empty_closeout_snapshot():
    assert sync.closeout_page("2026-12-15", closeout()) == (
        "# 2026-12-15\n\n## Done\n\n- None\n\n## Findings\n\n- None\n"
        "\n## Lessons\n\n- None\n\n## Harness changes\n\n- None\n\n"
        "Next session: PR 4\nOwner minutes: 0\nWhat's next asks: 0\n"
    )


@pytest.mark.parametrize(
    ("used", "result"),
    [
        (0, (0, "2026-12-15T22:30:00Z", "green")),
        (69, (69, "2026-12-15T22:30:00Z", "green")),
        (70, (70, "2026-12-15T22:30:00Z", "amber")),
        (84, (84, "2026-12-15T22:30:00Z", "amber")),
        (85, (85, "2026-12-15T22:30:00Z", "red")),
        (-1, (None, "2026-12-15T22:30:00Z", "amber")),
        (True, (None, "2026-12-15T22:30:00Z", "amber")),
        (float("nan"), (None, "2026-12-15T22:30:00Z", "amber")),
        (float("inf"), (None, "2026-12-15T22:30:00Z", "amber")),
    ],
)
def test_usage_window_percentage_boundaries(used, result):
    assert sync.window({"used_percentage": used, "resets_at": "2026-12-15T22:30:00Z"}, NOW) == result


@pytest.mark.parametrize(
    ("reset", "result"),
    [
        ("2026-12-15T21:59:59Z", (None, "unknown", "amber")),
        ("2026-12-15T22:00:00Z", (None, "unknown", "amber")),
        ("2026-12-15T22:00:01Z", (30, "2026-12-15T22:00:01Z", "green")),
    ],
)
def test_usage_window_reset_boundary(reset, result):
    assert sync.window({"used_percentage": 30, "resets_at": reset}, NOW) == result


@pytest.mark.parametrize(
    ("claude", "codex", "mode"),
    [
        (69, 69, "**Mode:** normal"),
        (70, 85, "**Mode:** tight: Claude; low: Codex"),
        (85, 70, "**Mode:** tight: Codex; low: Claude"),
    ],
)
def test_usage_table_mode(claude, codex, mode):
    data = {
        model: {
            "five_hour": {"used_percentage": used, "resets_at": "2026-12-15T22:30:00Z"},
            "seven_day": {"used_percentage": 69, "resets_at": "2026-12-16T22:00:00Z"},
        }
        for model, used in (("claude", claude), ("codex", codex))
    }
    assert sync.usage_table(data, NOW)[0] == mode


def test_first_fetch_failure_renders_fallback_pages(checkout, frozen, monkeypatch, capsys):
    root, vault = checkout
    pulls = []

    def usage_page(data, pulled, now):
        pulls.append(pulled)
        return "# Usage now\n"

    monkeypatch.setattr(sync, "pull", lambda path: False)
    monkeypatch.setattr(sync, "usage_page", usage_page)
    assert sync.main(vault_args(root, vault)) == 1
    assert capsys.readouterr().err == "vault update FAILED\n"
    assert pulls == [False]
    assert read(vault / "_live/usage.md") == "# Usage now\n\nvault update FAILED.\n"
    assert read(vault / "_live/Session.md") == "# Session · updated 22:00 UTC\n\nvault update FAILED.\n"


def test_mark_failed_appends_usage_status_when_footer_is_absent(tmp_path):
    path = tmp_path / "_live/usage.md"
    put(path, "Old reading\n")
    assert sync.mark_failed(tmp_path, "usage.md", "") is True
    assert path.read_bytes() == b"Old reading\n\nvault update FAILED.\n"


def test_log_update_ignores_malformed_history(tmp_path):
    path = tmp_path / "runs/vault/updates.jsonl"
    put(path, "invalid-json\n")
    sync.log_update(tmp_path, NOW, True, 0, False)
    assert read(path) == (
        'invalid-json\n{"at": "2026-12-15T22:00:00+00:00", "ok": true, "seconds": 0, '
        '"changed": false, "largest_gap_minutes": 0.0}\n'
    )


def test_cli_logs_inside_vault_lock(checkout, frozen, monkeypatch):
    root, vault = checkout
    real_lock = tasks.runs_lock
    real_log = sync.log_update
    events = []

    @contextmanager
    def track_lock(locked_root, directory):
        with real_lock(locked_root, directory):
            if directory == "vault":
                events.append(("enter", locked_root))
            try:
                yield
            finally:
                if directory == "vault":
                    events.append(("exit", locked_root))

    def track_log(log_root, *args):
        events.append(("append", log_root))
        return real_log(log_root, *args)

    monkeypatch.setattr(tasks, "runs_lock", track_lock)
    monkeypatch.setattr(sync, "log_update", track_log)
    assert sync.main(vault_args(root, vault)) == 0
    assert events == [("enter", root), ("append", root), ("exit", root)]


def test_latest_close_refuses_link_before_scanning(tmp_path, monkeypatch):
    closed = tmp_path / "runs/session/closed"
    closed.parent.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    directory_link(closed, outside)
    scans = []
    real_iterdir = Path.iterdir

    def track_scan(path):
        if path == closed:
            scans.append(path)
        return real_iterdir(path)

    monkeypatch.setattr(Path, "iterdir", track_scan)
    with pytest.raises(tasks.Refused) as error:
        tasks.latest_close(tmp_path)
    assert str(error.value) == "Unsafe path."
    assert scans == []


def test_latest_close_selects_newest_record(tmp_path):
    closed = tmp_path / "runs/session/closed"
    put_json(closed / "2026-12-14.json", closeout(next_session="Earlier"))
    newer = closeout(next_session="Later")
    put_json(closed / "2026-12-15.json", newer)
    assert tasks.latest_close(tmp_path) == ("2026-12-15", newer)


def test_latest_close_refuses_impossible_date(tmp_path):
    put_json(tmp_path / "runs/session/closed/2026-02-31.json", closeout())
    with pytest.raises(ValueError) as error:
        tasks.latest_close(tmp_path)
    assert str(error.value) == "day is out of range for month"


def test_latest_close_returns_none_for_empty_directory(tmp_path):
    (tmp_path / "runs/session/closed").mkdir(parents=True)
    assert tasks.latest_close(tmp_path) is None


@pytest.mark.parametrize(
    ("state", "summary_kind"),
    [
        pytest.param({"run_id": "a" * 32, "status": "completed"}, "link", id="linked-summary"),
        pytest.param({"run_id": "a" * 32, "status": "completed"}, "empty", id="empty-summary"),
        pytest.param({"run_id": "b" * 32, "status": "completed"}, "file", id="mismatched-id"),
        pytest.param([], "file", id="non-object-state"),
    ],
)
def test_codex_finished_requires_matching_state_and_nonempty_plain_summary(tmp_path, state, summary_kind):
    run_id = "a" * 32
    run = tmp_path / "runs/task-launcher" / run_id
    put_json(run / "state.json", state)
    summary = run / "summary.md"
    if summary_kind == "link":
        outside = tmp_path / "outside.md"
        put(outside, "Finished summary\n")
        file_link(summary, outside)
    else:
        put(summary, "" if summary_kind == "empty" else "Finished summary\n")
    assert tasks.codex_finished(tmp_path, run_id) is False


def test_codex_finished_refuses_summary_replaced_by_directory(tmp_path, monkeypatch):
    run_id = "a" * 32
    run = tmp_path / "runs/task-launcher" / run_id
    put_json(run / "state.json", {"run_id": run_id, "status": "completed"})
    summary = run / "summary.md"
    put(summary, "Finished summary\n")
    real_plain, real_stat = tasks.plain, Path.stat

    def swap_after_validation(root, path):
        real_plain(root, path)
        if path == summary:
            summary.unlink()
            summary.mkdir()

    def stat_with_nonzero_directory_size(path, *args, **kwargs):
        info = real_stat(path, *args, **kwargs)
        if path == summary and stat.S_ISDIR(info.st_mode):
            return SimpleNamespace(st_mode=info.st_mode, st_size=1)
        return info

    monkeypatch.setattr(tasks, "plain", swap_after_validation)
    monkeypatch.setattr(Path, "stat", stat_with_nonzero_directory_size)
    assert tasks.codex_finished(tmp_path, run_id) is False
    assert summary.is_dir()


@pytest.fixture
def branch_head(tmp_path, monkeypatch):
    head = "a" * 40
    monkeypatch.setattr(tasks, "git", lambda *args, **kwargs: head)
    return head, tmp_path / "runs/host" / head


@pytest.mark.parametrize(
    ("commit", "line"),
    [("a" * 40, "GATE PASS"), ("a" * 40, 7), ("b" * 40, GATE_LINE)],
    ids=["incomplete-pass", "numeric-pass", "stale-commit"],
)
def test_branch_events_refuses_invalid_gate(tmp_path, branch_head, commit, line):
    _, directory = branch_head
    put_json(directory / "full_gate.json", {"commit": commit, "line": line})
    assert tasks.branch_events(tmp_path, tmp_path, "feat/example") == (False, False)


@pytest.mark.parametrize(
    ("commit", "completed", "clean"),
    [
        ("a" * 40, False, True),
        ("a" * 40, True, False),
        ("a" * 40, 1, True),
        ("a" * 40, True, 1),
        ("b" * 40, True, True),
    ],
    ids=["incomplete", "unclean", "numeric-completed", "numeric-clean", "stale-commit"],
)
def test_branch_events_refuses_invalid_review(tmp_path, branch_head, commit, completed, clean):
    _, directory = branch_head
    put_json(directory / "review.json", {"commit": commit, "completed": completed, "clean": clean})
    assert tasks.branch_events(tmp_path, tmp_path, "feat/example") == (False, False)


def test_branch_events_ignores_malformed_gate_json(tmp_path, branch_head):
    _, directory = branch_head
    put(directory / "full_gate.json", "{")
    assert tasks.branch_events(tmp_path, tmp_path, "feat/example") == (False, False)


@pytest.mark.parametrize("tip", ["not-an-oid", "prefix-" + "a" * 40], ids=["invalid", "embedded-oid"])
def test_branch_events_checks_tip_before_event_reads(tmp_path, monkeypatch, tip):
    reads = []
    monkeypatch.setattr(tasks, "git", lambda *args, **kwargs: tip)
    monkeypatch.setattr(tasks, "event_json", lambda *args: reads.append(args))
    assert tasks.branch_events(tmp_path, tmp_path, "feat/example") == (False, False)
    assert reads == []


def test_tick_does_not_infer_merge_wait_when_history_is_unavailable(tmp_path, monkeypatch):
    original = session(task(1, "Open PR", pr=82, branch="feat/passing"))
    path = put_json(tmp_path / "runs/session/tasks.json", original)
    monkeypatch.setattr(tasks, "branch_events", lambda *args: (True, False))
    assert tasks.tick(tmp_path, tmp_path, None) == (original, [])
    assert json.loads(read(path)) == original


def test_tick_does_not_resave_completed_tasks(tmp_path, monkeypatch):
    original = session(task(1, "Merged PR", state="done", pr=82))
    path = put_json(tmp_path / "runs/session/tasks.json", original)
    writes = []
    monkeypatch.setattr(tasks, "save", lambda *args: writes.append(args))
    assert tasks.tick(tmp_path, tmp_path, {82}) == (original, [])
    assert writes == []
    assert json.loads(read(path)) == original


@pytest.mark.parametrize(
    ("events", "automatic"),
    [((False, False), []), ((True, False), ["merge PR #82"])],
    ids=["branch-looked-up-once", "automatic-wait-deduplicated"],
)
def test_tick_reuses_shared_branch_events_and_deduplicates_waits(tmp_path, monkeypatch, events, automatic):
    original = session(
        task(1, "First", pr=82, branch="feat/shared"),
        task(2, "Second", pr=82, branch="feat/shared"),
    )
    put_json(tmp_path / "runs/session/tasks.json", original)
    lookups = []

    def track_branch(root, branch_root, branch):
        lookups.append(branch)
        return events

    monkeypatch.setattr(tasks, "branch_events", track_branch)
    assert tasks.tick(tmp_path, tmp_path, set()) == (original, automatic)
    assert lookups == ["feat/shared"]


def test_tick_cli_deduplicates_manual_and_automatic_waits(tmp_path, monkeypatch, capsys):
    put_json(
        tmp_path / "runs/session/tasks.json",
        session(task(1, "Open PR", pr=82, branch="feat/passing"), waiting=["merge PR #82"]),
    )
    monkeypatch.setattr(tasks, "branch_events", lambda *args: (True, False))
    monkeypatch.setattr(tasks, "merged_prs", lambda path: set())
    assert tasks.main(["--main-root", str(tmp_path), "tick"]) == 0
    assert json.loads(capsys.readouterr().out)["waiting"] == ["merge PR #82"]


def test_merged_prs_uses_first_parent_history(tmp_path):
    root = tmp_path / "repo"
    init(root)
    git(root, "switch", "-c", "feat/outer")
    git(root, "switch", "-c", "feat/inner")
    git(root, "commit", "--allow-empty", "-m", "Inner work")
    git(root, "switch", "feat/outer")
    git(root, "merge", "--no-ff", "feat/inner", "-m", "Merge pull request #81 from owner/example")
    git(root, "switch", "master")
    git(root, "merge", "--no-ff", "feat/outer", "-m", "Merge pull request #82 from owner/example")
    git(root, "update-ref", "refs/remotes/github/master", "HEAD")
    assert tasks.merged_prs(root) == {82}


def test_merged_prs_requires_whole_merge_subject(tmp_path, monkeypatch):
    monkeypatch.setattr(
        tasks,
        "git",
        lambda *args: "Notes: Merge pull request #81 from owner/example\nMerge pull request #82 from owner/example",
    )
    assert tasks.merged_prs(tmp_path) == {82}


def test_output_replaces_unencodable_characters_on_cp1253_console(monkeypatch):
    with io.BytesIO() as raw, io.TextIOWrapper(raw, encoding="cp1253", errors="strict", newline="\n") as console:
        with monkeypatch.context() as patch:
            patch.setattr(sys, "stdout", console)
            tasks.output("⭐")
        console.flush()
        assert raw.getvalue() == b'"?"\n'


_VALID_TASK = task(1, "Valid")


@pytest.mark.parametrize(
    ("data", "message"),
    [
        pytest.param(session(dict(_VALID_TASK, text=7)), "Invalid text.", id="numeric-text"),
        pytest.param(session(dict(_VALID_TASK, text=" ")), "Invalid text.", id="blank-text"),
        pytest.param(session(dict(_VALID_TASK, text="bad\nline")), "Invalid text.", id="multiline-text"),
        pytest.param(dict(session(_VALID_TASK), waiting=""), "Invalid list.", id="waiting-string"),
        pytest.param([], "Invalid session.", id="session-list"),
        pytest.param(dict(session(_VALID_TASK), extra_field=0), "Invalid session.", id="extra-session-field"),
        pytest.param(dict(session(), tasks={}), "Invalid session.", id="tasks-mapping"),
        pytest.param(session(None), "Invalid task.", id="task-null"),
        pytest.param(session({"id": 1, "text": "Valid", "state": "todo"}), "Invalid task.", id="missing-kind"),
        pytest.param(session(dict(_VALID_TASK, extra_field=0)), "Invalid task.", id="extra-task-field"),
        pytest.param(session(dict(_VALID_TASK, id=True)), "Invalid task.", id="boolean-id"),
        pytest.param(session(dict(_VALID_TASK, id=0)), "Invalid task.", id="zero-id"),
        pytest.param(session(_VALID_TASK, task(1, "Duplicate")), "Invalid task.", id="duplicate-id"),
        pytest.param(session(dict(_VALID_TASK, state="unexpected")), "Invalid task.", id="invalid-state"),
        pytest.param(session(dict(_VALID_TASK, kind="unexpected")), "Invalid task.", id="invalid-kind"),
        pytest.param(session(dict(_VALID_TASK, pr=0)), "Invalid task.", id="invalid-pr"),
        pytest.param(session(dict(_VALID_TASK, gate=1, branch="feat/valid")), "Invalid task.", id="numeric-gate"),
        pytest.param(session(dict(_VALID_TASK, gate=True)), "Invalid task.", id="gate-without-branch"),
        pytest.param(session(dict(_VALID_TASK, review=1, branch="feat/valid")), "Invalid task.", id="numeric-review"),
        pytest.param(session(dict(_VALID_TASK, review=True)), "Invalid task.", id="review-without-branch"),
        pytest.param(session(dict(_VALID_TASK, branch="feat/../bad")), "Invalid branch.", id="branch-parent"),
        pytest.param(session(dict(_VALID_TASK, branch="!bad")), "Invalid branch.", id="branch-character"),
        pytest.param(session(dict(_VALID_TASK, codex_run="a" * 31)), "Invalid Codex run ID.", id="short-codex-id"),
        pytest.param(
            session(task(1, "First", "current"), task(2, "Second", "current")),
            "Invalid session.",
            id="two-current-tasks",
        ),
    ],
)
def test_start_rejects_invalid_session_data(tmp_path, capsys, data, message):
    path = put_json(tmp_path / "input.json", data)
    assert tasks.main(["--main-root", str(tmp_path), "start", "--file", str(path)]) == 1
    assert capsys.readouterr().err == message + "\n"
    assert not (tmp_path / "runs/session/tasks.json").exists()


@pytest.mark.parametrize(
    ("kind", "message"),
    [("directory", "Invalid JSON file."), ("missing", "JSON file unavailable."), ("malformed", "Invalid JSON file.")],
)
def test_start_requires_readable_json_file(tmp_path, capsys, kind, message):
    path = tmp_path / "input.json"
    if kind == "directory":
        path.mkdir()
    elif kind == "malformed":
        path.write_bytes(b"{")
    assert tasks.main(["--main-root", str(tmp_path), "start", "--file", str(path)]) == 1
    assert capsys.readouterr().err == message + "\n"
    assert not (tmp_path / "runs/session/tasks.json").exists()


@pytest.mark.parametrize(
    "data",
    [
        pytest.param([], id="closeout-list"),
        pytest.param(closeout(extra_field=0), id="extra-field"),
        pytest.param(closeout(owner_minutes=True), id="boolean-minutes"),
        pytest.param(closeout(owner_minutes=-1), id="negative-minutes"),
    ],
)
def test_close_rejects_invalid_closeout_without_saving(tmp_path, frozen, capsys, data):
    path = put_json(tmp_path / "input.json", data)
    assert tasks.main(["--main-root", str(tmp_path), "close", "--file", str(path)]) == 1
    assert capsys.readouterr().err == "Invalid closeout.\n"
    assert not (tmp_path / "runs/session/closed/2026-12-15.json").exists()


def test_close_accepts_zero_owner_minutes(tmp_path, frozen):
    path = put_json(tmp_path / "input.json", closeout(owner_minutes=0))
    assert tasks.main(["--main-root", str(tmp_path), "close", "--file", str(path)]) == 0
    assert json.loads(read(tmp_path / "runs/session/closed/2026-12-15.json"))["owner_minutes"] == 0


def test_cli_invalid_command_has_fixed_diagnostic(capsys):
    with pytest.raises(SystemExit) as error:
        tasks.main(["unknown"])
    assert error.value.code == 1
    captured = capsys.readouterr()
    assert captured.err == "Invalid command.\n"
    assert captured.out == ""


def test_cli_oserror_has_fixed_diagnostic(tmp_path, monkeypatch, capsys):
    def unavailable(*args):
        raise OSError("local detail")

    monkeypatch.setattr(tasks, "edit", unavailable)
    assert tasks.main(["--main-root", str(tmp_path), "show"]) == 1
    assert capsys.readouterr().err == "Session state unavailable.\n"
