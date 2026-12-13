"""Verify closeout lessons using local Git and emit a JSON report."""

import argparse
import ast
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from collections import Counter
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path

if __package__:
    from . import harvest_check
    from .learning_review import ARCHIVE, valid_date
    from .shared_core import HEADING, ROLES, CoreError, checked_path
else:
    import harvest_check
    from learning_review import ARCHIVE, valid_date

    from shared_core import HEADING, ROLES, CoreError, checked_path

LESSONS = "docs/LESSONS.md"
APPLIED = "shared_core/lessons/applied.md"
APPROVALS = "docs/learning/approvals.md"
PROCESS = "docs/learning/process.md"
RULES = "shared_core/rules/agents.md"
PLAN = "docs/PLAN.md"
SKILLS = "shared_core/skills/index.md"
HOOKS = "shared_core/hooks/index.md"
GUIDES = {f"docs/learning/expertise/{name}.md" for name in ("claude-builder", "codex", "reviewer")}
FIXED = {LESSONS, APPLIED, APPROVALS, PROCESS, RULES, PLAN, SKILLS, HOOKS, "AGENTS.md", *GUIDES}
LESSON_ID = r"L-[0-9]{8}-[0-9]+"
APPROVAL_ID = r"A-[a-zA-Z0-9-]+"
MODEL = r"[a-zA-Z0-9][a-zA-Z0-9._/-]*"
SHA = r"[0-9a-f]{40}"
DIGEST = r"[0-9a-f]{64}"
SAFE_PATH = re.compile(r"(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.[a-zA-Z0-9]+")
TYPES = {
    "rule": {"rule", "plan", "guide"},
    "expertise": {"applied", "expertise"},
    "skill": {"skill-index", "skill-body"},
    "test": {"locked-test"},
    "hook": {"hook-index", "hook-body", "test-proof"},
}


class EvidenceError(ValueError):
    """Fixed diagnostic for invalid inputs or an unverified claim."""


class ExpiredDeferral(EvidenceError):
    """The recorded follow-up date has passed."""


def git(root, *args, allowed=(0,)):
    result = subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        capture_output=True,
        check=False,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_OPTIONAL_LOCKS": "0"},
    )
    if result.returncode not in allowed:
        raise EvidenceError("Git input is missing or invalid.")
    return result.stdout


def eligible(path):
    if path in FIXED:
        return True
    if not SAFE_PATH.fullmatch(path.removeprefix(".claude/hooks/")):
        return False
    return (
        path.startswith(("shared_core/commands/", "shared_core/skills/"))
        and path.endswith(".md")
        or path.startswith(("scripts/", ".claude/hooks/"))
        and path.endswith(".py")
        or path.startswith(("checks/proposed/", "checks/locked/"))
        and path.endswith(".py")
    )


def decode(data):
    value = data.decode("utf-8").replace("\r\n", "\n")
    if "\x00" in value or "\r" in value or value.startswith("\ufeff"):
        raise EvidenceError("Evidence input must be UTF-8 text.")
    return value


class Repository:
    def __init__(self, root, base, priors):
        self.root = root
        if not root.is_dir() or root.resolve() != root.absolute() or git(root, "rev-parse", "--show-prefix").strip():
            raise EvidenceError("Expected the unlinked checkout root.")
        if len(set(priors)) != len(priors):
            raise EvidenceError("Prior implementing commits must be unique.")
        for commit in (base, *priors):
            if not re.fullmatch(SHA, commit) or git(root, "cat-file", "-t", commit) != b"commit\n":
                raise EvidenceError("Expected a full commit ID.")
            if git(root, "merge-base", "HEAD", commit).strip() != commit.encode():
                raise EvidenceError("Evidence commits must be reachable from HEAD.")

        self.trees = {}
        self.deltas = {}
        self.deltas["diff"] = (base, None, self.changed(base))
        for commit in priors:
            parent = git(root, "rev-parse", "--verify", f"{commit}^").strip().decode("ascii")
            self.deltas[commit] = (parent, commit, self.changed(parent, commit))
        paths = FIXED | set().union(*(paths for _, _, paths in self.deltas.values()))
        # Only the fixed inputs and paths independently discovered by Git are read.
        paths |= {
            re.sub(r"^checks/locked/", "checks/proposed/", path) for path in paths if path.startswith("checks/locked/")
        }
        paths.add(ARCHIVE)
        self.current = {}
        for path in sorted(paths):
            item = checked_path(root, path)
            if item.exists():
                if not item.is_file():
                    raise EvidenceError("Evidence input is not a regular file.")
                self.current[path] = decode(item.read_bytes())
        self.before = self.tree(base, paths)
        self.snapshots = {
            key: (self.tree(start, paths), self.tree(end, paths) if end else self.current, changed)
            for key, (start, end, changed) in self.deltas.items()
        }

    def current_section(self, path, anchor):
        # Unchanged evidence must still be a Git-discovered, approved landing.
        if path not in self.current:
            tracked = git(self.root, "ls-files", "-z", "--cached", "--", f":(literal){path}")
            if tracked.split(b"\x00") != [path.encode(), b""]:
                return ""
            item = checked_path(self.root, path)
            if not item.is_file():
                return ""
            self.current[path] = decode(item.read_bytes())
        return section(self.current[path], anchor, path)

    def changed(self, base, end=None):
        data = git(
            self.root,
            "diff",
            "--no-ext-diff",
            "--no-textconv",
            "--no-renames",
            "--name-only",
            "-z",
            base,
            *([end] if end else []),
            "--",
        )
        if end is None:
            data += git(self.root, "ls-files", "-z", "--others", "--exclude-standard")
        return {path for path in data.decode("utf-8", errors="surrogateescape").split("\x00") if eligible(path)}

    def tree(self, commit, paths):
        if commit not in self.trees:
            values = {}
            for entry in git(self.root, "ls-tree", "-r", "-z", commit).split(b"\x00"):
                if not entry:
                    continue
                meta, _, raw_path = entry.partition(b"\t")
                path = raw_path.decode("utf-8", errors="surrogateescape")
                if path in paths:
                    mode, kind, oid = meta.split()
                    if mode not in {b"100644", b"100755"} or kind != b"blob":
                        raise EvidenceError("Evidence input is not a regular Git blob.")
                    values[path] = decode(git(self.root, "cat-file", "blob", oid.decode("ascii")))
            self.trees[commit] = values
        return self.trees[commit]


def normalize(text):
    return "\n".join(line.strip() for line in text.splitlines() if line.strip())


def section(text, anchor, path=""):
    """Read a unique nonempty heading, numbered rule/point, or Python function."""
    if path.endswith(".py"):
        body = ast.parse(text)
        functions = [node for node in body.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
        matches = [node for node in functions if node.name == anchor]
        if len(matches) != 1:
            return ""
        if path.startswith("checks/"):
            return "\n".join(ast.dump(node) for node in ast.walk(matches[0]) if isinstance(node, ast.Assert))
        return ast.dump(matches[0])

    if anchor.startswith("row/"):
        title = anchor.removeprefix("row/")
        if not title:
            return ""
        rows = [line for line in text.splitlines() if line.startswith("|") and line.split("|")[1].strip() == title]
        return rows[0] if len(rows) == 1 else ""

    numbered = re.fullmatch(r"(?:rule|point)-([0-9]+)", anchor)
    pattern = r"^([0-9]+)\. (.+)$" if numbered else HEADING
    bounds = list(re.finditer(pattern, text, re.MULTILINE)) if numbered else list(pattern.finditer(text))
    wanted = numbered[1] if numbered else anchor
    indexes = [index for index, match in enumerate(bounds) if match[1] == wanted]
    if len(indexes) != 1:
        return ""
    index = indexes[0]
    end = bounds[index + 1].start() if index + 1 < len(bounds) else len(text)
    start = bounds[index].start(2) if numbered else bounds[index].end()
    # A numbered item's last paragraph must not absorb a later section.
    block = text[start:end]
    next_heading = HEADING.search(block)
    return normalize(block[: next_heading.start()] if next_heading else block)


@dataclass(frozen=True)
class Lesson:
    label: str
    line: str
    suffix: str
    original: str

    @property
    def wording(self):
        return self.line if self.label.startswith("line-") else self.line.rsplit(" · ", 1)[0]

    def tags(self):
        if self.label.startswith("line-"):
            raise EvidenceError("Missing or invalid id tag.")
        fields = self.wording.split(" · ", 2)
        if len(fields) != 3 or not re.fullmatch(r"- [0-9]{4}-[0-9]{2}-[0-9]{2}", fields[0]) or not all(fields):
            raise EvidenceError("Expected date, event and next action before the tags.")
        tags = {}
        try:
            tokens = shlex.split(self.suffix)
        except ValueError as error:
            raise EvidenceError("Malformed lesson tags.") from error
        known = {"id", "rev", "model", "scope", "type", "evidence", "reason", "next-review", "approval", "model-reason"}
        for token in tokens:
            key, _, value = token.partition("=")
            if key not in known or key in tags or not value.strip() or not value.isprintable():
                raise EvidenceError("Malformed or duplicate lesson tag.")
            tags[key] = value
        for key, pattern in (
            ("id", LESSON_ID),
            ("model", MODEL),
            ("rev", r"[1-9][0-9]*"),
            ("type", "|".join(TYPES)),
        ):
            if not re.fullmatch(pattern, tags.get(key, "")):
                raise EvidenceError(f"Missing or invalid {key} tag.")
        if tags["model"] == "unknown" and not tags.get("model-reason"):
            raise EvidenceError("An unknown model needs a model-reason.")
        return tags


def ledger(text):
    if text is None or text.splitlines()[:1] != ["# LESSONS"]:
        raise EvidenceError("Missing or invalid lesson log.")
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("- "):
            if number != 1 and line.strip() and (rows or not line.startswith("One line per lesson: ")):
                raise EvidenceError("Invalid lesson line; use the documented format.")
            continue
        _, separator, suffix = line.rpartition(" · ")
        match = re.match(rf"id=({LESSON_ID})(?:\s|$)", suffix) if separator else None
        rows.append(Lesson(match[1] if match else f"line-{number}", " ".join(line.split()), suffix, line))
    return rows


def approval_row(text, ref, lesson_id=None):
    if not re.fullmatch(APPROVAL_ID, ref):
        return ""
    rows = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) != 5:
            continue
        identifiers = cells[1].split()
        if f"approval-id={ref}" in identifiers and (lesson_id is None or lesson_id in identifiers):
            rows.append(re.fullmatch(r'Approved\. Owner: "([^"]+)"', cells[3]))
    return rows[0][1] if len(rows) == 1 and rows[0] else ""


def has_role_effects(block):
    return all(re.search(rf"^- {role}: \S", block, re.MULTILINE) for role in ROLES)


def role_scope(tags, repo):
    scope = tags.get("scope", "all")
    if scope == "all" and "approval" not in tags:
        return scope
    model = scope.removeprefix("model/")
    if not scope.startswith("model/") or not re.fullmatch(MODEL, model):
        raise EvidenceError("Invalid scope tag.")
    approved = approval_row(repo.current.get(APPROVALS, ""), tags.get("approval", ""), tags["id"])
    words = re.findall(MODEL, approved)
    if model not in words:
        raise EvidenceError("Model scope needs recorded owner approval for this model.")
    return scope


def review_date(tags, today):
    reason = tags.get("reason", "").strip()
    if reason.rstrip(".").casefold() in {"", "n/a", "tbd", "pending", "none", "unknown", "later"}:
        raise EvidenceError("Missing verified evidence or a concrete reason and next-review date.")
    raw = tags.get("next-review", "")
    try:
        until = date.fromisoformat(raw)
    except ValueError as error:
        raise EvidenceError("Missing or invalid next-review date.") from error
    if until.isoformat() != raw:
        raise EvidenceError("Invalid next-review date.")
    if until < today:
        raise ExpiredDeferral("Expired next-review date; record a fresh disposition.")
    return raw


def landing(path, kind):
    fixed = {
        RULES: "rule",
        PLAN: "plan",
        "AGENTS.md": "guide",
        APPLIED: "applied",
        SKILLS: "skill-index",
        HOOKS: "hook-index",
    }
    if path in fixed:
        return fixed[path]
    if path in GUIDES:
        return "expertise"
    if path.startswith(("shared_core/commands/", "shared_core/skills/")) and path.endswith(".md"):
        return "skill-body"
    if path.startswith(("scripts/", ".claude/hooks/")) and path.endswith(".py"):
        return "hook-body"
    if path.startswith("checks/locked/") and path.endswith(".py") and kind == "test":
        return "locked-test"
    if path.startswith(("checks/proposed/", "checks/locked/")) and path.endswith(".py"):
        return "test-proof"
    return ""


def valid_mutation_score(record):
    score = re.search(r"\b([0-9]+)/([1-9][0-9]*)\b", record)
    accepted = re.findall(r"(?:^|[\s|])accepted=([^\s|]*)", record)
    if not score or len(accepted) > 1 or (accepted and not re.fullmatch(r"[0-9]+", accepted[0])):
        return False
    try:
        killed, total = map(int, score.groups())
        accepted_count = int(accepted[0]) if accepted else 0
    except ValueError:
        return False
    return killed + accepted_count == total


def verify_lock(repo, path, anchor, block, before, after):
    approval = re.search(r"^- lock-approval: (\S+)$", block, re.MULTILINE)
    words = approval_row(repo.current.get(APPROVALS, ""), approval[1] if approval else "")
    source = path.replace("checks/locked/", "checks/proposed/", 1)
    mutation = re.search(r"^- mutation: (\S+)$", block, re.MULTILINE)
    records = [
        line
        for line in repo.current.get(PROCESS, "").splitlines()
        if mutation and f"mutation-id={mutation[1]}" in line.split() and re.search(rf"\b{re.escape(anchor)}\b", line)
    ]
    if len(records) != 1 or not valid_mutation_score(records[0]):
        raise EvidenceError("Locked test needs recorded mutation evidence.")
    move = rf"\bgit (?:-C \S+ )?mv {'-f ' if path in before else ''}"
    if not re.search(move + rf"{re.escape(source)} {re.escape(path)}(?:\s|$)", words):
        raise EvidenceError("Locked test needs the recorded owner approval for its exact move.")
    if source in after or source in repo.current or not section(before.get(source, ""), anchor, source):
        raise EvidenceError("Locked test needs a verified move from its proposed regression.")
    if section(before[source], anchor, source) != section(after[path], anchor, path):
        raise EvidenceError("Locked assertion differs from the approved proposed assertion.")


def claims(tags):
    for claim in tags["evidence"].split(";"):
        match = re.fullmatch(rf"([^#]+)#([^@]+)@(diff|{SHA}):({DIGEST})", claim)
        if not match:
            raise EvidenceError("Malformed evidence reference.")
        yield match.groups()


def verify_evidence(repo, tags, block, *, historical=False):
    kind = tags["type"]
    landings = {}
    seen = set()
    for path, anchor, revision, digest in claims(tags):
        category = landing(path, kind)
        if (
            not eligible(path)
            or category not in TYPES[kind]
            or (path, anchor) in seen
            or (not historical and revision not in repo.snapshots)
        ):
            raise EvidenceError("Evidence needs distinct approved landings and a recorded comparison.")
        if historical:
            new = repo.current_section(path, anchor)
            if not new:
                raise EvidenceError(f"Missing current anchor for {category} evidence.")
        else:
            before, after, changed = repo.snapshots[revision]
            old = section(before.get(path, ""), anchor, path)
            new = section(after.get(path, ""), anchor, path)
            current = section(repo.current.get(path, ""), anchor, path)
            if path not in changed or not new or old == new:
                raise EvidenceError(f"Missing changed anchor for {category} evidence.")
            if new != current:
                raise EvidenceError(f"Stale {category} evidence; the candidate anchor has changed.")
            if category == "locked-test":
                verify_lock(repo, path, anchor, block, before, after)
        if hashlib.sha256(new.encode("utf-8")).hexdigest() != digest:
            raise EvidenceError(f"Wrong digest for {category} evidence.")
        seen.add((path, anchor))
        if category == "applied" and anchor != tags["id"]:
            raise EvidenceError("Applied directive must name this lesson.")
        landings.setdefault(category, []).append((path, new))
    required = TYPES[kind]
    if landings.keys() != required:
        raise EvidenceError(f"Missing evidence for {', '.join(sorted(required - landings.keys()))}.")
    if kind == "rule" and sorted(body for _, body in landings["rule"]) != sorted(body for _, body in landings["guide"]):
        raise EvidenceError("Generated rule body must match the source rule.")
    if kind in {"skill", "hook"}:
        index = "\n".join(body for _, body in landings[f"{kind}-index"])
        if any(f"`{path}`" not in index for path, _ in landings[f"{kind}-body"]):
            raise EvidenceError("Evidence index must name the changed enforcement or procedure.")
        if kind == "skill" and "`docs/learning/skills.md`" not in index:
            raise EvidenceError("Skill evidence needs a measurement in the skill-use log.")


def disposition(lesson, repo, today, previous, *, historical=False, reworded=False):
    tags = lesson.tags()
    if previous and previous.line != lesson.line and int(tags["rev"]) <= int(previous.tags()["rev"]):
        raise EvidenceError("A materially revised lesson must advance its rev tag.")
    if reworded and not tags.get("evidence"):
        raise EvidenceError("A reworded lesson needs verified evidence.")
    scope = role_scope(tags, repo)
    row = {"id": tags["id"], "type": tags["type"], "scope": scope, "model": tags["model"]}
    block = section(repo.current[APPLIED], tags["id"])
    if tags.get("evidence"):
        if "reason" in tags or "next-review" in tags:
            raise EvidenceError("Choose applied evidence or a dated reason.")
        if not re.search(r"^- action: \S", block, re.MULTILINE):
            raise EvidenceError("Applied directive needs a preventive action or section reference.")
        if not has_role_effects(block):
            raise EvidenceError("Applied directive needs an effect for each of the four roles.")
        verify_evidence(repo, tags, block, historical=historical)
        return {**row, "status": "applied"}
    if scope != "all" and not has_role_effects(block):
        raise EvidenceError("Model scope needs an effect or exclusion for each of the four roles.")
    return {**row, "status": "pending", "next_review": review_date(tags, today)}


def retired_lessons(repo):
    old = repo.before.get(ARCHIVE, "").splitlines()
    current = repo.current.get(ARCHIVE, "").splitlines()
    retired = Counter()
    pattern = (
        rf"RETIRED ([0-9-]+): ([^|]+) \| source={re.escape(LESSONS)} \| id=([^|]+) \| "
        r"(?:superseded-by=[a-zA-Z0-9_./-]+ \| )?approval=A-[a-zA-Z0-9_-]+ \| (- .+)"
    )
    for record in set(current).difference(old):
        match = re.fullmatch(pattern, record)
        if not match:
            continue
        day, reason, anchor, original = match.groups()
        token = rf"(?<![\w-]){re.escape(anchor)}(?![\w-])"
        fields_valid = all(part.strip() and part.isprintable() for part in (reason, anchor))
        if valid_date(day) and fields_valid and re.search(token, original):
            retired[original] += 1
    return retired


def reworded_lessons(previous, current, tagged_before, retired):
    paired = tagged_before.keys() & {lesson.label for lesson in current}
    old_wording = Counter(lesson.wording for lesson in previous if lesson.label not in paired)
    new_wording = Counter(lesson.wording for lesson in current if lesson.label not in paired)
    removed = old_wording - new_wording
    for lesson in previous:
        if lesson.label not in paired and removed[lesson.wording] and retired[lesson.original]:
            removed[lesson.wording] -= 1
            retired[lesson.original] -= 1
    # Added wording may replace any disappearance that lacks a retirement record.
    replacements = new_wording - old_wording if any(removed.values()) else Counter()
    return {
        lesson.label
        for lesson in current
        if (
            lesson.wording != tagged_before[lesson.label].wording
            if lesson.label in paired
            else lesson.wording in replacements
        )
    }


def check(repo, today, *, gate=False, alarms=None, cohort=None):
    previous = ledger(repo.before.get(LESSONS))
    current = ledger(repo.current.get(LESSONS))
    if not repo.current.get(APPLIED, "").startswith("# Applied lessons\n"):
        raise EvidenceError("Missing or invalid applied lesson index.")
    history = Counter(lesson.line for lesson in previous)
    tagged_before = {lesson.label: lesson for lesson in previous if not lesson.label.startswith("line-")}
    reworded = reworded_lessons(previous, current, tagged_before, retired_lessons(repo))
    seen, results = set(), []
    for lesson in current:
        tagged = not lesson.label.startswith("line-")
        if not tagged and history[lesson.line]:
            history[lesson.line] -= 1
            continue
        historical = False
        try:
            if lesson.label in seen:
                raise EvidenceError("Duplicate lesson ID.")
            seen.add(lesson.label)
            old = tagged_before.get(lesson.label)
            unchanged = old is not None and old.line == lesson.line
            if gate and unchanged:
                continue
            if cohort is not None and not unchanged:
                cohort.add(lesson.label)
            historical = unchanged and "evidence" in lesson.tags()
            result = disposition(lesson, repo, today, old, historical=historical, reworded=lesson.label in reworded)
            if cohort is not None:
                tags = lesson.tags()
                result["revision"] = int(tags["rev"])
                key = "evidence" if result["status"] == "applied" else "reason"
                result[key] = tags[key]
            results.append(result)
        except (EvidenceError, CoreError, OSError, UnicodeError, SyntaxError) as error:
            message = str(error) if isinstance(error, EvidenceError) else "Invalid or unreadable lesson evidence."
            result = {"id": lesson.label, "status": "failed", "error": message}
            results.append(result)
            if alarms is not None and tagged:
                if isinstance(error, ExpiredDeferral):
                    alarm = "lesson-expired"
                elif historical:
                    alarm = "lesson-evidence-drift"
                else:
                    alarm = "lesson-unapplied"
                alarms.append((alarm, lesson.label, f"{lesson.label}: {message}"))
                if cohort is not None:
                    result["alarm"] = alarm
                    with suppress(EvidenceError):
                        tags = lesson.tags()
                        result.update(revision=int(tags["rev"]), type=tags["type"], scope=tags.get("scope", "all"))
    for label in sorted(tagged_before.keys() - seen):
        if "evidence" not in tagged_before[label].tags():
            message = "Pending lesson removed without disposition."
            results.append({"id": label, "status": "failed", "error": message})
            if alarms is not None:
                alarms.append(("lesson-unapplied", label, f"{label}: {message}"))
    return results


def gate_arguments(root, base):
    """Find prior references in materially changed rows. The checker validates each SHA."""
    path = checked_path(root, LESSONS)
    if not path.is_file():
        raise EvidenceError("Missing or invalid lesson log.")
    old = {lesson.line for lesson in ledger(decode(git(root, "show", f"{base}:{LESSONS}")))}
    priors = set()
    for lesson in ledger(decode(path.read_bytes())):
        if lesson.line not in old and not lesson.label.startswith("line-"):
            with suppress(EvidenceError):
                tags = lesson.tags()
                if "evidence" in tags:
                    priors.update(revision for _, _, revision, _ in claims(tags) if revision != "diff")
    return [arg for revision in sorted(priors) for arg in ("--prior", revision)]


def report(args, today, *, gate=False):
    alarms, cohort = [], set()
    results = check(
        Repository(args.root, args.base, args.prior),
        today,
        gate=gate,
        alarms=None if gate else alarms,
        cohort=cohort if args.cohort else None,
    )
    failed = any(row["status"] == "failed" for row in results)
    payload = {"version": 1, "status": "failed" if failed else "ok", "lessons": results}
    if args.cohort:
        payload["cohort"] = sorted(cohort)
    if alarms:
        for line in harvest_check.record_lesson_alarms(args.root, today.isoformat(), alarms):
            print(line, file=sys.stderr)
    return int(failed), payload


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--base", required=True, help="Recorded session starting commit")
    parser.add_argument("--prior", action="append", default=[], help="Earlier reachable implementing commit")
    parser.add_argument("--cohort", action="store_true", help="include new and revised IDs for harvest")
    parser.add_argument("--gate", action="store_true", help=argparse.SUPPRESS)
    return parser.parse_args(argv)


def gate_lines(root, ref):
    try:
        base = git(root, "merge-base", "HEAD", ref).strip().decode("ascii")
        args = parse_args(["--gate", "--root", str(root), "--base", base, *gate_arguments(root, base)])
        _, payload = report(args, datetime.now(UTC).date(), gate=True)
        return [f"LESSON FAIL {row['id']}: {row['error']}" for row in payload["lessons"] if row["status"] == "failed"]
    except Exception:  # noqa: BLE001 - any checker exception must fail the gate
        return ["LESSON FAIL: invalid lesson input or checker error."]


def main(argv=None, *, today=None):
    args = parse_args(argv)
    try:
        code, payload = report(args, today or datetime.now(UTC).date(), gate=args.gate)
    except (EvidenceError, CoreError, OSError, UnicodeError) as error:
        message = str(error) if isinstance(error, EvidenceError) else "Evidence input is unreadable or unsafe."
        print(json.dumps({"version": 1, "status": "error", "error": message}))
        return 2
    print(json.dumps(payload))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
