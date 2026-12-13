"""Closeout lesson lifecycle checks against isolated local Git fixtures."""

import hashlib
import json
from datetime import date

import pytest

from scripts import lesson_evidence as evidence
from scripts.lesson_evidence import git

TODAY = "2026-12-13"
LESSON = "L-20261213-01"
LOG = "docs/LESSONS.md"
APPLIED = "shared_core/lessons/applied.md"
ARCHIVE = "docs/learning/retired.md"
OLD = "- 2026-12-10 · Old event · Keep legacy wording"
REASON = 'reason="Awaiting owner approval for test_regression.py"'
ROLES = (
    "- action: Verify the regression before marking it solved.\n"
    "- builder: Confirm the change.\n"
    "- coder: Supply evidence.\n"
    "- reviewer: Check the exact assertion.\n"
    "- relay: Report missing approval.\n"
)


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def commit(root):
    git(root, "add", ".")
    git(root, "commit", "-qm", "Evidence fixture")
    return git(root, "rev-parse", "HEAD").decode().strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.invalid")
    git(tmp_path, "config", "user.name", "Fixture")
    git(tmp_path, "config", "core.autocrlf", "false")
    git(tmp_path, "config", "commit.gpgsign", "false")
    write(tmp_path, LOG, f"# LESSONS\n\n{OLD}\n")
    write(tmp_path, APPLIED, "# Applied lessons\n")
    return tmp_path, commit(tmp_path)


def check(repo, capsys, *args):
    root, base = repo
    code = evidence.main(["--root", str(root), "--base", base, *args], today=date.fromisoformat(TODAY))
    return code, json.loads(capsys.readouterr().out)


def record(root, tags, extra=""):
    write(root, LOG, f"# LESSONS\n\n{OLD}\n- {TODAY} · A regression · Verify it · id={LESSON} {tags}\n")
    if extra:
        write(root, APPLIED, f"# Applied lessons\n\n## {LESSON}\n{ROLES}{extra}")


def claim(path, anchor, payload):
    digest = hashlib.sha256(payload.encode()).hexdigest()
    return f"{path}#{anchor}@diff:{digest}"


@pytest.mark.parametrize(
    ("case", "error"),
    [
        ("legacy-guide", "Evidence needs distinct approved landings and a recorded comparison."),
        ("missing-guide", "Missing evidence for expertise."),
        ("wrong-lesson", "Applied directive must name this lesson."),
    ],
)
def test_expertise_rejects_invalid_landings(repo, capsys, case, error):
    root, _ = repo
    guide = "docs/learning/expertise/claude-builder.md"
    write(root, guide, "## Closeout\nNew guidance.\n")
    claims = [claim(guide, "Closeout", "New guidance."), claim(APPLIED, LESSON, ROLES.strip())]
    extra = "\n"
    if case == "legacy-guide":
        legacy = "docs/learning/expertise/claude.md"
        write(root, legacy, "## Closeout\nLegacy guidance.\n")
        claims.append(claim(legacy, "Closeout", "Legacy guidance."))
    elif case == "missing-guide":
        claims.pop(0)
    else:
        other = "L-20261213-02"
        extra = f"\n## {other}\n{ROLES}"
        claims[1] = claim(APPLIED, other, ROLES.strip())
    record(root, f'rev=1 model=gpt-6.2-sol type=expertise evidence="{";".join(claims)}"', extra=extra)

    code, report = check(repo, capsys)
    assert code == 1
    assert report["lessons"] == [{"id": LESSON, "status": "failed", "error": error}]


@pytest.mark.parametrize("name", ["codex", "reviewer"])
def test_expertise_accepts_role_guide(repo, capsys, name):
    root, _ = repo
    guide = f"docs/learning/expertise/{name}.md"
    write(root, guide, "## Closeout\nNew guidance.\n")
    claims = [claim(guide, "Closeout", "New guidance."), claim(APPLIED, LESSON, ROLES.strip())]
    record(root, f'rev=1 model=gpt-6.2-sol type=expertise evidence="{";".join(claims)}"', extra="\n")

    code, report = check(repo, capsys)
    assert code == 0
    assert report["lessons"] == [
        {"id": LESSON, "type": "expertise", "scope": "all", "model": "gpt-6.2-sol", "status": "applied"}
    ]


@pytest.mark.parametrize("resolution", ["renew", "apply"])
def test_expired_untouched_closeout(repo, capsys, resolution):
    root, _ = repo
    record(root, f"rev=1 model=gpt-6.2-sol type=expertise {REASON} next-review=2026-12-12")
    base = commit(root)
    alarms = root / "docs/learning/alarms.md"
    expected = {
        "id": LESSON,
        "status": "failed",
        "error": "Expired next-review date; record a fresh disposition.",
        "alarm": "lesson-expired",
        "revision": 1,
        "type": "expertise",
        "scope": "all",
    }
    for _ in range(2):
        code, report = check((root, base), capsys, "--cohort")
        assert code == 1
        assert report["cohort"] == []
        assert report["lessons"] == [expected]
    assert alarms.read_text(encoding="utf-8").count(f"| lesson-expired | {LESSON} |") == 1
    saved = alarms.read_bytes()
    if resolution == "renew":
        record(root, 'rev=2 model=gpt-6.2-sol type=expertise reason="Owner review scheduled" next-review=2026-12-15')
    else:
        guide = "docs/learning/expertise/claude-builder.md"
        write(root, guide, "## Closeout\nNew guidance.\n")
        claims = ";".join([claim(guide, "Closeout", "New guidance."), claim(APPLIED, LESSON, ROLES.strip())])
        record(root, f'rev=2 model=gpt-6.2-sol type=expertise evidence="{claims}"', extra="\n")
    code, report = check((root, base), capsys, "--cohort")
    assert code == 0
    assert report["cohort"] == [LESSON]
    outcome = report["lessons"][0]
    assert outcome["status"] == ("pending" if resolution == "renew" else "applied")
    assert outcome["revision"] == 2
    if resolution == "renew":
        assert outcome["reason"] == "Owner review scheduled"
    else:
        assert outcome["evidence"] == claims
    assert alarms.read_bytes() == saved


@pytest.mark.parametrize("change", ["revert", "delete-file", "delete-heading"])
def test_recheck_unchanged_application(repo, capsys, change):
    root, base = repo
    guide = "docs/learning/expertise/claude-builder.md"
    write(root, guide, "## Closeout\nOriginal guidance.\n")
    base = commit(root)
    write(root, guide, "## Closeout\nNew guidance.\n")
    claims = [claim(guide, "Closeout", "New guidance."), claim(APPLIED, LESSON, ROLES.strip())]
    record(root, f'rev=1 model=gpt-6.2-sol type=expertise evidence="{";".join(claims)}"', extra="\n")
    assert check((root, base), capsys)[0] == 0
    applied = commit(root)
    code, report = check((root, applied), capsys)
    assert code == 0
    assert report["lessons"][0]["status"] == "applied"

    if change == "delete-file":
        (root / guide).unlink()
    else:
        text = "## Unrelated\nNew guidance.\n" if change == "delete-heading" else "## Closeout\nOriginal guidance.\n"
        write(root, guide, text)
    for _ in range(2):
        code, report = check((root, applied), capsys)
        assert code == 1
        message = (
            "Wrong digest for expertise evidence."
            if change == "revert"
            else "Missing current anchor for expertise evidence."
        )
        assert report["lessons"] == [{"id": LESSON, "status": "failed", "error": message}]
    log = (root / "docs/learning/alarms.md").read_text(encoding="utf-8")
    assert log.count(f"| lesson-evidence-drift | {LESSON} |") == 1


@pytest.mark.parametrize(
    ("case", "change"),
    [
        ("new", None),
        ("successor", ("approval=", f"superseded-by={LESSON} | approval=")),
        ("absent", None),
        ("old", None),
        ("text", ("Check   it", "Check it")),
        ("date", (TODAY, "2026-02-31")),
        ("reason", ("Obsolete", " ")),
        ("control", ("Obsolete", "Obsolete\t")),
        ("source", (LOG, APPLIED)),
        ("anchor", ("id=old-0", "id=old")),
        ("blank", ("id=old-0", "id= ")),
        ("approval", ("approval=A-retire-1 | ", "")),
        ("mixed", None),
        ("cap", None),
    ],
)
def test_retirement_records(repo, capsys, case, change):
    root, _ = repo
    size, removed, retired = {"cap": (58, 3, 3), "mixed": (2, 2, 1)}.get(case, (1, 1, 1))
    header = "# LESSONS\n\n"
    old = [f"- 2026-12-10 · old-{i} · Check   it\n" for i in range(size)]
    records = "".join(
        f"RETIRED {TODAY}: Obsolete | source={LOG} | id=old-{i} | approval=A-retire-1 | {old[i]}"
        for i in range(retired)
    )
    write(root, LOG, header + "".join(old))
    if case == "old":
        write(root, ARCHIVE, records)
    base = commit(root)
    if change:
        records = records.replace(*change)
    if case != "absent":
        write(root, ARCHIVE, records * (2 if case == "old" else 1))
    added = [
        f"- {TODAY} · Event {i} · Verify it · id=L-20261213-{i} rev=1 model=gpt-6.2-sol "
        f"type=expertise {REASON} next-review=2026-12-15\n"
        for i in range(retired)
    ]
    write(root, LOG, header + "".join(old[removed:] + added))
    if case == "cap":
        assert len((root / LOG).read_bytes().splitlines()) == 60
    code, report = check((root, base), capsys)
    passed = case in {"new", "successor", "cap"}
    assert code == (0 if passed else 1)
    expected = ("pending", None) if passed else ("failed", "A reworded lesson needs verified evidence.")
    assert [(row["status"], row.get("error")) for row in report["lessons"]] == [expected] * retired
