import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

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
    git(tmp_path, "clone", "--origin", "github", "--no-hardlinks", str(root), str(vault))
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
    if os.name == "nt":
        subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(outside)], check=True, capture_output=True
        )
    else:
        link.symlink_to(outside, target_is_directory=True)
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
    if os.name == "nt":
        subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(outside)], check=True, capture_output=True
        )
    else:
        link.symlink_to(outside, target_is_directory=True)
    path = put_json(root / "input.json", session(task(1, "Safe")))
    assert tasks.main(["--main-root", str(root), "start", "--file", str(path)]) == 1
    assert capsys.readouterr().err == "Unsafe path.\n"
    with pytest.raises(ValueError, match=r"^Unsafe path\.$"):
        sync.log_update(root, NOW, True, 0, False)
    assert list(outside.iterdir()) == []
