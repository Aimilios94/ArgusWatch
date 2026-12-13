"""Closeout evidence checks against isolated local Git fixtures."""

import hashlib
import json
import subprocess
import sys
from datetime import date

import pytest

from scripts import lesson_evidence as evidence

TODAY = "2026-12-13"
LESSON = "L-20261213-01"
LOG = "docs/LESSONS.md"
APPLIED = "shared_core/lessons/applied.md"
APPROVALS = "docs/learning/approvals.md"
PROCESS = "docs/learning/process.md"
PROPOSED = "checks/proposed/example/test_regression.py"
LOCKED = "checks/locked/example/test_regression.py"
REGRESSION = "def test_exact():\n    assert outcome == 17\n"
# Python 3.12 ast.dump output; this test passed in the Codex container on 13 Dec 2026.
ASSERTION = "Assert(test=Compare(left=Name(id='outcome', ctx=Load()), ops=[Eq()], comparators=[Constant(value=17)]))"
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


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], text=True, encoding="utf-8").strip()


def commit(root):
    git(root, "add", ".")
    git(root, "commit", "-qm", "Evidence fixture")
    return git(root, "rev-parse", "HEAD")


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


def claim(path, anchor, payload, revision="diff"):
    digest = hashlib.sha256(payload.encode()).hexdigest()
    return f"{path}#{anchor}@{revision}:{digest}"


def tagged(root, kind, claims):
    record(root, f'rev=1 model=gpt-6.2-sol type={kind} evidence="{";".join(claims)}"')


def record_lock(root, process):
    write(root, PROPOSED, REGRESSION)
    commit(root)
    write(root, LOCKED, REGRESSION)
    (root / PROPOSED).unlink()
    write(
        root,
        APPROVALS,
        f'| {TODAY} | Lock approval-id=A-lock | yes | Approved. Owner: "Yes, git mv {PROPOSED} {LOCKED}" | done |\n',
    )
    write(root, PROCESS, process)
    write(root, APPLIED, f"# Applied lessons\n\n## {LESSON}\n{ROLES}- lock-approval: A-lock\n- mutation: M-lock\n")
    return commit(root)


@pytest.mark.parametrize("kind", ["rule", "expertise", "skill", "test", "hook"])
def test_each_landing(repo, capsys, kind):
    root, base = repo
    applied = f"# Applied lessons\n\n## {LESSON}\n{ROLES}"
    write(root, APPLIED, applied)
    args = ()
    if kind == "rule":
        rule = "Verify changed anchors."
        plan = "Run validation before publication."
        write(root, "shared_core/rules/agents.md", f"26. {rule}\n")
        write(root, "AGENTS.md", f"26. {rule}\n")
        write(root, "docs/PLAN.md", f"55. {plan}\n")
        claims = [
            claim("shared_core/rules/agents.md", "rule-26", rule),
            claim("AGENTS.md", "rule-26", rule),
            claim("docs/PLAN.md", "point-55", plan),
        ]
    elif kind == "expertise":
        guide = "Explain how to check the claim."
        path = "docs/learning/expertise/claude.md"
        write(root, path, f"## Closeout\n{guide}\n")
        claims = [claim(path, "Closeout", guide), claim(APPLIED, LESSON, ROLES.strip())]
    elif kind == "skill":
        body = "scripts/check.py is run before closing."
        path = "shared_core/commands/review-gate.md"
        index = f"Read `{path}` and record results in `docs/learning/skills.md`."
        write(root, path, f"# Command\n{body}\n")
        write(root, "shared_core/skills/index.md", f"# Review\n{index}\n")
        claims = [claim("shared_core/skills/index.md", "Review", index), claim(path, "Command", body)]
    elif kind == "hook":
        path = "scripts/stop.py"
        index = f"Run `{path}` before closing."
        write(root, path, "def stop():\n    return 17\n")
        write(root, PROPOSED, REGRESSION)
        write(root, "shared_core/hooks/index.md", f"# Stop\n{index}\n")
        claims = [
            claim("shared_core/hooks/index.md", "Stop", index),
            claim(
                path,
                "stop",
                "FunctionDef(name='stop', args=arguments(posonlyargs=[], args=[], "
                "kwonlyargs=[], kw_defaults=[], defaults=[]), body=[Return(value=Constant(value=17))], "
                "decorator_list=[], type_params=[])",
            ),
            claim(PROPOSED, "test_exact", ASSERTION),
        ]
    else:
        prior = record_lock(root, "| mutation-id=M-lock | test_exact | 3/3 |\n")
        args = ("--prior", prior)
        claims = [claim(LOCKED, "test_exact", ASSERTION, prior)]

    tagged(root, kind, claims)
    assert check((root, base), capsys, *args) == (
        0,
        {
            "version": 1,
            "status": "ok",
            "lessons": [{"id": LESSON, "type": kind, "scope": "all", "model": "gpt-6.2-sol", "status": "applied"}],
        },
    )
    if kind == "test":
        approval = (root / APPROVALS).read_text(encoding="utf-8")
        write(root, APPROVALS, approval.replace("git mv ", "git mv -f "))
        code, report = check((root, base), capsys, *args)
        assert code == 1
        assert report["lessons"][0]["error"] == "Locked test needs the recorded owner approval for its exact move."
        write(root, APPROVALS, approval)
        (root / PROCESS).unlink()
        code, report = check((root, base), capsys, *args)
        assert code == 1
        assert report["lessons"][0]["error"] == "Locked test needs recorded mutation evidence."
        write(root, PROCESS, "| mutation-id=M-lock | test_exact | 4/3 |\n")
        code, report = check((root, base), capsys, *args)
        assert code == 1
        assert report["lessons"][0]["error"] == "Locked test needs recorded mutation evidence."
    tagged(root, kind, claims[:-1])
    code, report = check((root, base), capsys, *args)
    assert code == 1
    assert report["lessons"][0]["id"] == LESSON


@pytest.mark.parametrize(
    ("result", "expected_code"),
    [
        ("2/3 |", 1),
        ("2/3 | accepted=1 |", 0),
        ("2/3 | accepted=2 |", 1),
        ("2/3 |\n| accepted=1 |", 1),
        ("3/3 | accepted=0 |", 0),
        ("3/3 | accepted=1 |", 1),
        ("3/3 | accepted= |", 1),
        ("2/3 | accepted=1x |", 1),
        ("2/3 | accepted=1 accepted=1 |", 1),
        ("4/3 | accepted=-1 |", 1),
    ],
)
def test_locked_mutation_score(repo, capsys, result, expected_code):
    root, _ = repo
    prior = record_lock(root, f"| mutation-id=M-lock | test_exact | {result}\n")
    tagged(root, "test", [claim(LOCKED, "test_exact", ASSERTION, prior)])

    code, report = check(repo, capsys, "--prior", prior)
    assert code == expected_code
    if expected_code == 0:
        assert report["lessons"][0]["status"] == "applied"
    else:
        assert report["lessons"][0]["error"] == "Locked test needs recorded mutation evidence."


@pytest.mark.parametrize(
    ("case", "tag", "message"),
    [
        ("missing", "", "Missing verified evidence or a concrete reason and next-review date."),
        (
            "placeholder",
            "reason=pending next-review=2026-12-14",
            "Missing verified evidence or a concrete reason and next-review date.",
        ),
        ("undated", REASON, "Missing or invalid next-review date."),
        ("invalid", f"{REASON} next-review=2026-02-29", "Missing or invalid next-review date."),
        ("not-iso", f"{REASON} next-review=20261214", "Invalid next-review date."),
        ("expired", f"{REASON} next-review=2026-12-12", "Expired next-review date; record a fresh disposition."),
        ("pending-lock", f"{REASON} next-review=2026-12-13", None),
        ("false", "", "Wrong digest for expertise evidence."),
        ("unrelated", "", "Missing changed anchor for expertise evidence."),
        ("stale", "", "Stale expertise evidence; the candidate anchor has changed."),
        ("deleted-input", "", "Missing or invalid lesson log."),
        ("bad-input", "", "Missing or invalid applied lesson index."),
        ("garbled-log", "", "Invalid lesson line; use the documented format."),
        ("invalid-base", "", "Expected a full commit ID."),
        ("renewed", "", None),
        ("expired-from-base", "", "Expired next-review date; record a fresh disposition."),
        ("revised-without-bump", "", "A materially revised lesson must advance its rev tag."),
        ("removed-pending", "", "Pending lesson removed without disposition."),
        ("false-path", "", "Evidence needs distinct approved landings and a recorded comparison."),
    ],
)
def test_unapplied(repo, capsys, case, tag, message):
    root, base = repo
    standard = "rev=1 model=gpt-6.2-sol type=test"
    record(root, f"{standard} {tag}")
    if case in {"false", "unrelated", "stale", "false-path"}:
        path = "docs/learning/expertise/claude.md"
        write(root, LOG, f"# LESSONS\n\n{OLD}\n")
        write(root, path, "## Closeout\nOriginal guidance.\n")
        base = commit(root)
        write(root, APPLIED, f"# Applied lessons\n\n## {LESSON}\n{ROLES}")
        write(root, path, "## Closeout\nOriginal guidance.\n## Another section\nUnrelated.\n")
        guide = claim(path, "Closeout", "Original guidance.")
        args = ()
        if case in {"false", "stale"}:
            write(root, path, "## Closeout\nNew guidance.\n")
            if case == "stale":
                prior = commit(root)
                args = ("--prior", prior)
                guide = claim(path, "Closeout", "New guidance.", prior)
                write(root, path, "## Closeout\nChanged again.\n")
        if case == "false-path":
            guide = claim("/outside.md", "Closeout", "Original guidance.")
        tagged(root, "expertise", [guide, claim(APPLIED, LESSON, ROLES.strip())])
        code, report = check((root, base), capsys, *args)
    elif case in {"expired-from-base", "revised-without-bump", "removed-pending", "renewed"}:
        record(root, f"{standard} {REASON} next-review=2026-12-12")
        base = commit(root)
        if case == "revised-without-bump":
            record(root, f"{standard} {REASON} next-review=2026-12-14")
        if case == "renewed":
            record(root, f"{standard.replace('rev=1', 'rev=2')} {REASON} next-review={TODAY}")
        if case == "removed-pending":
            write(root, LOG, f"# LESSONS\n\n{OLD}\n")
        code, report = check((root, base), capsys)
    else:
        if case == "deleted-input":
            (root / LOG).unlink()
        if case == "bad-input":
            write(root, APPLIED, "Invalid\n")
        if case == "garbled-log":
            write(root, LOG, "# LESSONS\nContents omitted\n")
        if case == "invalid-base":
            base = "HEAD"
        code, report = check((root, base), capsys)
    if message is None:
        assert code == 0
        assert report["lessons"] == [
            {
                "id": LESSON,
                "type": "test",
                "scope": "all",
                "model": "gpt-6.2-sol",
                "status": "pending",
                "next_review": "2026-12-13",
            }
        ]
    elif case in {"deleted-input", "bad-input", "garbled-log", "invalid-base"}:
        assert code == 2
        assert report == {"version": 1, "status": "error", "error": message}
    else:
        assert code == 1
        assert report["lessons"] == [{"id": LESSON, "status": "failed", "error": message}]
    if case == "missing":
        completed = subprocess.run(
            [sys.executable, evidence.__file__, "--root", str(root), "--base", base],
            capture_output=True,
            check=False,
        )
        assert completed.returncode == 1
        assert json.loads(completed.stdout) == report


def test_model_scope(repo, capsys):
    root, _ = repo
    assert check(repo, capsys) == (0, {"version": 1, "status": "ok", "lessons": []})
    write(root, LOG, f"# LESSONS\n\n{OLD.replace('wording', 'guidance')}\n")
    code, report = check(repo, capsys)
    assert code == 1
    assert report["lessons"] == [{"id": "line-3", "status": "failed", "error": "Missing or invalid id tag."}]

    standard = f"rev=1 model=gpt-6.2-sol type=test {REASON} next-review=2026-12-14"
    record(root, standard)
    assert check(repo, capsys)[1]["lessons"][0]["scope"] == "all"
    scoped = f"{standard} scope=model/gpt-6.2-sol approval=A-example"
    record(root, scoped, extra="\n")
    code, report = check(repo, capsys)
    assert code == 1
    assert report["lessons"] == [
        {"id": LESSON, "status": "failed", "error": "Model scope needs recorded owner approval for this model."}
    ]
    write(
        root,
        APPROVALS,
        f'| {TODAY} | {LESSON} approval-id=A-example | yes | Owner: "Denied for gpt-6.2-sol" | done |\n',
    )
    assert check(repo, capsys)[0] == 1
    write(
        root,
        APPROVALS,
        f'| {TODAY} | {LESSON} approval-id=A-example | yes | Approved. Owner: "Only gpt-6.2-sol" | done |\n',
    )
    assert check(repo, capsys) == (
        0,
        {
            "version": 1,
            "status": "ok",
            "lessons": [
                {
                    "id": LESSON,
                    "type": "test",
                    "scope": "model/gpt-6.2-sol",
                    "model": "gpt-6.2-sol",
                    "status": "pending",
                    "next_review": "2026-12-14",
                }
            ],
        },
    )
    write(root, APPLIED, f"# Applied lessons\n\n## {LESSON}\n{ROLES.rsplit('- relay:', 1)[0]}")
    code, report = check(repo, capsys)
    assert code == 1
    assert report["lessons"][0]["error"] == "Model scope needs an effect or exclusion for each of the four roles."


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
        guide = "docs/learning/expertise/claude.md"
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
    guide = "docs/learning/expertise/claude.md"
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
