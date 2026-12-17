"""Publish a reviewed commit from the owner's trusted main checkout."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

if __package__:
    from . import session_checks as checks
    from . import session_host
    from .nightly_review import SECRET_PATTERNS
else:
    import session_checks as checks
    import session_host
    from nightly_review import SECRET_PATTERNS

MAIN = Path("C:/Projects/ArgusWatch")
PASS = re.compile(r"GATE PASS win=\d+/0/\d+ linux=\d+/0/\d+ ruff=ok newline=ok scope=ok locked=ok parity=ok")
ATTRIBUTION = re.compile(r"(?im)^\s*(?:Co-Authored-By\s*:|(?:🤖\s*)?Generated (?:with|by)\s+)")


def scan(value):
    if any(pattern.search(value) for _, pattern in SECRET_PATTERNS):
        raise checks.Refused("Possible credential refused.")


def changes(run, base, tip, allowed):
    if base == tip or run(["git", "merge-base", "--is-ancestor", base, tip], check=False).returncode:
        raise checks.Refused("Candidate must extend github/master.")
    seen = set(checks.tree(base, run).values())
    names = set()
    subjects = []
    for oid in run(["git", "rev-list", "--reverse", base + ".." + tip]).stdout.splitlines():
        if not checks.OID.fullmatch(oid):
            raise checks.Refused("Invalid commit list.")
        blobs = checks.tree(oid, run)
        changed = run(
            ["git", "diff-tree", "-m", "--root", "--no-commit-id", "-r", "--no-renames", "--name-only", "-z", oid]
        ).stdout.split("\0")
        for name in filter(None, changed):
            scan(name)
            if name.casefold().startswith("checks/locked/") and name not in allowed:
                raise checks.Refused("Locked file requires explicit approval.")
            names.add(name)
        for blob in set(blobs.values()) - seen:
            scan(run(["git", "cat-file", "blob", blob], encoding=None).stdout.decode("latin1"))
            seen.add(blob)
        message = run(["git", "show", "-s", "--format=%s%x00%B", oid]).stdout
        scan(message)
        subject, _, body = message.partition("\0")
        if ATTRIBUTION.search(body):
            raise checks.Refused("Commit contains a prohibited attribution line.")
        subjects.append(subject.rstrip() if subject.rstrip().isprintable() else ascii(subject.rstrip()))
    return subjects, sorted(names)


def publish(args, root, clone, run):
    branch = args.branch
    if not checks.BRANCH.fullmatch(branch) or ".." in branch:
        raise checks.Refused("Invalid branch.")
    scan(branch)
    run(["git", "check-ref-format", "refs/heads/" + branch])
    session_host.check_clone(clone)
    tip = checks.fetch(run, clone, branch)
    run(
        [
            "git",
            "fetch",
            "--no-tags",
            "--no-recurse-submodules",
            "github",
            "refs/heads/master:" + checks.github_base.BASE,
        ]
    )
    base = checks.checked_base(run)
    subjects, files = changes(run, base, tip, args.allow_locked)
    directory = root / "runs/host" / tip
    checks.plain(directory)
    review = checks.review_record(directory)
    reused_acceptance = (
        isinstance(review, dict)
        and isinstance(source := review.get("reused_from"), str)
        and source != tip
        and checks.OID.fullmatch(source)
        and review.get("clean") is False
    )
    if not reused_acceptance:
        counts = checks.clean_review_counts(review, tip)
    record = directory / "full_gate.json"
    checks.plain(record)
    gate = json.loads(record.read_text(encoding="utf-8"))
    if not (
        isinstance(gate, dict)
        and gate.get("commit") == tip
        and isinstance(line := gate.get("line"), str)
        and PASS.fullmatch(line)
    ):
        raise checks.Refused("Full gate pass required for this commit.")
    if reused_acceptance:
        accepted = gate.get("accepted")
        if not isinstance(accepted, list) or not accepted or any(not isinstance(loc, str) for loc in accepted):
            raise checks.Refused("Full gate requires a clean review of this commit.")
        counts = checks.accepted_review_counts(review, tip, accepted)
    checks.console_print(
        "\n".join([f"Branch {branch}", f"Commit {tip}", "Commit subjects", *subjects, "Changed files", *files])
    )
    if args.preview:
        return 0

    url = run(["git", "remote", "get-url", "--push", "--all", "github"]).stdout.strip()
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
        r"([\w-]+/[\w.-]+?)(?:\.git)?",
        url,
        re.ASCII,
    )
    if not match:
        raise checks.Refused("GitHub remote required.")
    repo = match[1]
    ref = "refs/heads/" + branch
    remote = run(["git", "ls-remote", "--refs", "github", ref]).stdout.split()
    if remote != [tip, ref]:
        run(["git", "push", "github", tip + ":" + ref])
    gh = ["gh", "pr"]
    try:
        prs = json.loads(
            run(
                [*gh, "list", "--repo", repo, "--state", "open", "--head", branch, "--json", "number,isCrossRepository"]
            ).stdout
        )
        if not isinstance(prs, list):
            raise checks.Refused("Invalid PR list.")
        for pr in prs:
            if isinstance(pr, dict) and pr.get("isCrossRepository") is False and type(pr.get("number")) is int:
                checks.console_print(f"https://github.com/{repo}/pull/{pr['number']}")
                return 0
        body = "\n".join(
            [
                "Commits",
                *("- " + s for s in subjects),
                "",
                f"Review: high={counts['high']} medium={counts['medium']} low={counts['low']}",
                line,
            ]
        )
        run(
            [
                *gh,
                "create",
                "--repo",
                repo,
                "--base",
                "master",
                "--head",
                branch,
                "--title",
                args.title or branch,
                "--body-file",
                "-",
            ],
            input=body,
        )
    except (ValueError, OSError, subprocess.SubprocessError):
        checks.console_print(
            f"PR unavailable. Rerunning retries only the PR step.\nhttps://github.com/{repo}/compare/master...{branch}",
            file=sys.stderr,
        )
        return 1
    checks.console_print("PR created.")
    return 0


class Parser(checks.ConsoleParser):
    def error(self, message):
        self.exit(2, "Invalid publish arguments.\n")


def main(argv=None, *, root=MAIN, clone=session_host.CLONE, runner=subprocess.run):
    parser = Parser(description=__doc__)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--title")
    parser.add_argument("--allow-locked", nargs="+", action="extend", default=[])
    parser.add_argument("--print", dest="preview", action="store_true")
    args = parser.parse_args(argv)

    def run(command, **kwargs):
        options = {
            "cwd": root,
            "capture_output": True,
            "encoding": "utf-8",
            "check": True,
            "env": {**os.environ, "GIT_NO_REPLACE_OBJECTS": "1", "UV_NO_ENV_FILE": "1"},
        }
        if "input" not in kwargs:
            options["stdin"] = subprocess.DEVNULL
        return runner(command, **(options | kwargs))

    try:
        if root.resolve() == clone.resolve() or (
            root == MAIN and (root.resolve() != session_host.ROOT or Path.cwd().resolve() != session_host.ROOT)
        ):
            raise checks.Refused("Run the trusted main checkout's publisher.")
        for path in (root / "runs", root / "runs/host", root / "runs/host/checks.lock"):
            checks.plain(path)
        with checks.host_lock(root):
            return publish(args, root, clone, run)
    except (ValueError, OSError, RecursionError, subprocess.SubprocessError) as error:
        checks.console_print(
            str(error) if isinstance(error, checks.Refused) else "Publish checks unavailable.", file=sys.stderr
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
