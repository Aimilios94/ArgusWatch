"""Owner-run worker review transport for the trusted host checks.

Run from the main checkout: uv run --no-env-file python scripts/worker_review.py --branch BRANCH --commit SHA
The commit must already be in the Codex clone's branch (fetch and fast-forward it first).
"""

import argparse
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

MAIN = Path("C:/Projects/ArgusWatch")
WORKER = "arguswatch-worker-1"
WORKER_REPO = "/projects/ArgusWatch"

# The transport takes its prompt and checked arguments on stdin. The worker
# creates its own prompt file, so no additional checkout or host mount is needed.
WORKER_REVIEW = r"""
import base64
import json
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

try:
    settings = tomllib.loads(Path("/home/agent/.vibe/config.toml").read_text(encoding="utf-8"))
except (OSError, ValueError):
    raise SystemExit("Worker Vibe settings unavailable.")
if (
    settings.get("default_approval_policy") != "ask"
    or settings.get("enable_auto_approve") is not False
    or settings.get("bypass_tool_permissions") is not False
):
    raise SystemExit("Worker Vibe permissions are unsafe.")
if subprocess.run(["git", "rev-parse", "--git-common-dir"], capture_output=True, timeout=10).returncode:
    raise SystemExit("Worker Git preflight failed.")

request = json.load(sys.stdin)
command = request["command"]
if command == ["vibe", "--help"]:
    result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=8)
    export = {}
else:
    name = command[2]
    with tempfile.TemporaryDirectory(prefix="arguswatch-vibe-review-") as directory:
        prompt, output = Path(directory) / "prompt.txt", Path(directory) / "export"
        prompt.write_bytes(base64.b64decode(request["prompt"], validate=True))
        command[10], command[20] = str(prompt), str(output)
        try:
            result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, timeout=300)
        except subprocess.TimeoutExpired as error:
            result = subprocess.CompletedProcess(command, 124, error.stdout or b"", error.stderr or b"")
        try:
            with (output / "export.json").open("rb") as stream:
                export = json.loads(stream.read(200_001))
            if not isinstance(export, dict):
                export = {}
        except (OSError, ValueError, RecursionError):
            export = {}
        listing = subprocess.run(["git", "worktree", "list", "--porcelain", "-z"],
                                 capture_output=True, text=True, timeout=5)
        for entry in listing.stdout.split("\0\0"):
            fields = entry.split("\0")
            if fields[0].startswith("worktree ") and f"branch refs/heads/vibe/{name}" in fields:
                removed = subprocess.run(["git", "worktree", "remove", "--", fields[0][9:]],
                                         capture_output=True, timeout=5)
                if removed.returncode == 0:
                    subprocess.run(["git", "branch", "-d", "--", f"vibe/{name}"],
                                   capture_output=True, timeout=5)

print(json.dumps({
    "exit": result.returncode,
    "stdout": base64.b64encode(result.stdout[:200_001]).decode("ascii"),
    "stderr": base64.b64encode(result.stderr[:20_000]).decode("ascii"),
    "export": export,
}, ensure_ascii=True))
"""


RAW_LIMIT = 6000
# Mistral varies the finding format between runs, so the prompt shows the one it must use.
FORMAT_NOTE = (
    "\nEvery finding must include a file:line with the line number, in exactly this form, one example:\n"
    "low | scripts/gate.py:295 | text\n"
    "Write only finding lines or exactly NO FINDINGS: no title, summary or notes before or after them."
)
# Vibe sometimes adds a closing remark after its answer. It may be dropped only when it cannot hide
# a finding: any word naming a severity, or any file:line, keeps the whole text (and NOT CLEAN).
# Word starts only, so inflected forms (highest, critically, lower) also keep the text.
SEVERITY_WORD = re.compile(r"\b(?:low|medium|high|critical)", re.IGNORECASE)
FILE_LINE = re.compile(r"\S:[0-9]")


def strip_trailing_prose(output, finding):
    """Return (answer, dropped lines). Fails closed: anything doubtful is returned unchanged."""
    lines = output.replace("\r\n", "\n").split("\n")
    last = None
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        if line == "NO FINDINGS" or finding.fullmatch(line):
            last = index
            continue
        break
    if last is None:
        return output, []
    dropped = [line for line in lines[last + 1 :] if line.strip()]
    if not dropped or any(SEVERITY_WORD.search(line) or FILE_LINE.search(line) for line in dropped):
        return output, []
    return "\n".join(lines[: last + 1]) + "\n", dropped


def show_raw_review(directory, printer):
    """On any failed review, show Vibe's raw text: a parse failure must not hide real findings."""
    try:
        raw = (directory / "review_output.txt").read_bytes()[:RAW_LIMIT].decode("utf-8", errors="replace")
    except OSError:
        return
    if raw.strip():
        printer(f"Raw review output (first {RAW_LIMIT} bytes of review_output.txt):\n{raw.rstrip()}")


def mounts_verified(run, refused):
    mounts = json.loads(run(["docker", "inspect", "--format", "{{json .Mounts}}", WORKER]).stdout)
    projects = [mount for mount in mounts if mount.get("Destination") == "/projects"]
    auth = [mount for mount in mounts if mount.get("Destination") == "/home/agent/.vibe"]
    if (
        len(projects) != 1
        or projects[0].get("Type") != "bind"
        or not re.search(r"(?:^|[\\/])c:?[\\/]projects[\\/]?$", projects[0].get("Source", ""), re.IGNORECASE)
        or len(auth) != 1
        or auth[0].get("Type") != "volume"
    ):
        raise refused("Worker mounts did not match the probe.")
    labels = json.loads(run(["docker", "volume", "inspect", "--format", "{{json .Labels}}", auth[0]["Name"]]).stdout)
    if (
        labels.get("com.docker.compose.project") != "arguswatch"
        or labels.get("com.docker.compose.volume") != "cli-auth"
    ):
        raise refused("Worker authentication volume did not match the probe.")


def worker_runner(checks, commit, run):
    def launch(command, **kwargs):
        options = {**kwargs, "env": {**kwargs["env"], "GIT_NO_REPLACE_OBJECTS": "1"}}
        if command[0] != "vibe":
            result = run(command, **options)
            if command[:2] == ["git", "fetch"]:
                fields = result.stdout.split()
                if len(fields) != 4 or fields[2] != commit:
                    raise checks.Refused("Fetched branch tip does not match the requested commit.")
            return result

        request = {"command": command}
        if command != ["vibe", "--help"]:
            prompt = Path(command[10])
            checks.plain(prompt)
            request["prompt"] = base64.b64encode(prompt.read_bytes()).decode("ascii")
        docker = [
            "docker",
            "exec",
            "-i",
            "-w",
            WORKER_REPO,
            "-e",
            "GIT_CONFIG_COUNT=1",
            "-e",
            "GIT_CONFIG_KEY_0=safe.directory",
            "-e",
            f"GIT_CONFIG_VALUE_0={WORKER_REPO}",
            WORKER,
            "python",
            "-c",
            WORKER_REVIEW,
        ]
        # The existing host review validates the command before this transport
        # runs and validates the findings before writing the gate's receipt.
        timeout = 20 if command == ["vibe", "--help"] else kwargs["timeout"] + 15
        result = run(
            docker,
            input=json.dumps(request).encode("ascii"),
            capture_output=True,
            timeout=timeout,
            check=False,
            env=options["env"],
        )
        if result.returncode:
            raise checks.Refused("Worker review transport or preflight failed.")
        try:
            data = json.loads(result.stdout)
            stdout = base64.b64decode(data["stdout"], validate=True)
            stderr = base64.b64decode(data["stderr"], validate=True)
            if type(data["exit"]) is not int or not isinstance(data["export"], dict):
                raise ValueError
        except (KeyError, TypeError, ValueError, RecursionError) as error:
            raise checks.Refused("Worker review result was unreadable.") from error
        if data["exit"] == 124:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"], output=stdout, stderr=stderr)
        if command != ["vibe", "--help"]:
            export_path = Path(command[20])
            checks.plain(export_path)
            export_path.mkdir(exist_ok=True)
            checks.write(export_path / "export.json", json.dumps(data["export"], ensure_ascii=True))
            try:
                answer, dropped = strip_trailing_prose(stdout.decode("utf-8"), checks.FINDING)
            except UnicodeDecodeError:
                dropped = []
            if dropped:
                stdout = answer.encode("utf-8")
                shown = checks.tail("\n".join(dropped), RAW_LIMIT)
                print(f"Dropped {len(dropped)} line(s) of trailing prose from the review:\n{shown}", file=sys.stderr)
        return subprocess.CompletedProcess(command, data["exit"], stdout, stderr)

    return launch


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--branch", required=True)
    parser.add_argument("--commit", required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    if root != MAIN.resolve():
        parser.error("Run from the trusted C:/Projects/ArgusWatch main checkout.")
    sys.path.insert(0, str(root))
    from scripts import session_checks as checks
    from scripts import session_host

    if FORMAT_NOTE not in checks.BRIEF:
        checks.BRIEF += FORMAT_NOTE
    if not checks.OID.fullmatch(args.commit):
        parser.error("--commit requires the full lowercase commit SHA.")
    try:

        def inspect(command):
            return subprocess.run(command, check=True, capture_output=True, encoding="utf-8", timeout=10)

        mounts_verified(inspect, checks.Refused)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError) as error:
        print(str(error) if isinstance(error, checks.Refused) else "Worker mount verification failed.", file=sys.stderr)
        return 1
    status = checks.main(
        ["review", "--branch", args.branch],
        root,
        session_host.CLONE,
        session_host.check_clone,
        runner=worker_runner(checks, args.commit, subprocess.run),
    )
    if status:
        show_raw_review(root / "runs" / "host" / args.commit, checks.console_print)
        return status
    try:
        checks.clean_counts(root / "runs" / "host" / args.commit, args.commit)
    except (OSError, ValueError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
