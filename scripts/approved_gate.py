"""Rehearse and authorize exact lock moves from the owner's trusted main checkout."""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from uuid import uuid4

if __name__ == "__main__":
    sys.dont_write_bytecode = True

if __package__:
    from . import github_base, tree_run
else:
    import github_base
    import tree_run

ROOT = Path(__file__).absolute().parents[1]
LOCAL = "runs/approved-gate"
PROPOSED = "checks/proposed/"
LOCKED = "checks/locked/"
BRANCH = re.compile(r"(chore|feat)/[A-Za-z0-9][A-Za-z0-9._/-]*")
OID = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
ID = re.compile(r"[a-f0-9]{32}")
COMPONENT = re.compile(r"[A-Za-z0-9_.-]+")
DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:\..*)?", re.IGNORECASE)
REGULAR = {b"100644", b"100755"}
SCRIPTS = (
    "approved_gate",
    "build_prompt",
    "core_events",
    "core_gate",
    "gate",
    "generate_core",
    "github_base",
    "harvest_check",
    "harvest_signals",
    "learning_review",
    "lesson_evidence",
    "session_checks",
    "session_host",
    "shared_core",
    "tree_run",
    "usage",
)
QUOTE_LIMIT = 1024
RECORD_LIMIT = 16_384
COMMAND_LIMIT = 8_000


class Refused(ValueError):
    """Fixed diagnostic suitable for the owner console."""


def git(root, *args, isolated=False):
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1")
    if isolated:
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", str(root), *args],
        cwd=root,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
        check=True,
        timeout=60,
    ).stdout


def plain(root, relative, *, directory=False, required=True):
    path = root
    parts = relative.split("/")
    for index, part in enumerate(parts):
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            if required:
                raise Refused("Required path is missing.") from None
            return None
        is_directory = directory or index < len(parts) - 1
        mode_ok = stat.S_ISDIR(info.st_mode) if is_directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
        if not mode_ok or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise Refused("Path must be a plain, unlinked file or directory.")
    return path


def valid_path(path, prefix):
    return (
        isinstance(path, str)
        and path.startswith(prefix)
        and all(
            COMPONENT.fullmatch(part)
            and not part.endswith(".")
            and not part.lower().startswith((".git", ".env"))
            and not DEVICE.fullmatch(part)
            for part in path[len(prefix) :].split("/")
        )
    )


def validate_moves(moves):
    if not isinstance(moves, list) or not moves:
        raise Refused("At least one move is required.")
    names = set()
    for move in moves:
        if not isinstance(move, dict) or set(move) != {"source", "target", "replace"}:
            raise Refused("Invalid move.")
        source, target, replace = move["source"], move["target"], move["replace"]
        if not valid_path(source, PROPOSED) or not valid_path(target, LOCKED) or type(replace) is not bool:
            raise Refused("Invalid move path.")
        if replace and (source[len(PROPOSED) :] != target[len(LOCKED) :] or not re.search(r"\.[A-Za-z0-9]+$", source)):
            raise Refused("Replacement must keep the same relative file name.")
        for path in (source, target):
            if path.lower() in names:
                raise Refused("Duplicate move path.")
            names.add(path.lower())


def revision(root, ref):
    value = git(root, "rev-parse", "--verify", ref).strip().decode("ascii")
    if not OID.fullmatch(value):
        raise Refused("Invalid commit.")
    return value


def checkout(root, branch):
    if not isinstance(branch, str) or not BRANCH.fullmatch(branch):
        raise Refused("Invalid branch.")
    ref = "refs/heads/" + branch
    git(root, "check-ref-format", ref)
    if git(root, "symbolic-ref", "HEAD").strip() != ref.encode():
        raise Refused("Check out the requested branch in trusted main.")
    if any(secret_path(os.fsdecode(path)) for path in git(root, "ls-files", "-z").split(b"\0")):
        raise Refused("Unsupported tracked path.")
    if git(root, "status", "--porcelain=v1", "--untracked-files=all"):
        raise Refused("Trusted main must be clean.")
    base = github_base.require_base(lambda *args: git(root, *args).decode("ascii"))
    head = revision(root, ref)
    git(root, "merge-base", "--is-ancestor", base, head)
    return base, head


def entries(root, commit, *paths):
    result = {}
    for entry in git(root, "ls-tree", "-r", "-z", "--full-tree", commit, "--", *paths).split(b"\0"):
        if entry:
            meta, name = entry.split(b"\t", 1)
            mode, _, blob = meta.split()
            result[os.fsdecode(name)] = (mode, blob)
    return result


def secret_path(name):
    return any(part.lower().startswith(".env") and part != ".env.example" for part in name.split("/"))


def trusted_scripts(root, base):
    paths = [f"scripts/{name}.py" for name in SCRIPTS]
    tree = entries(root, base, *paths)
    for path in paths:
        script = plain(root, path)
        mode, blob = tree.get(path, (None, None))
        if mode not in REGULAR or git(root, "hash-object", "--no-filters", "--", str(script)).strip() != blob:
            raise Refused("Trusted scripts differ from the canonical base.")


def changed(root, before, after):
    return {
        os.fsdecode(path)
        for path in git(root, "diff", "--no-renames", "--name-only", "-z", before, after, "--").split(b"\0")
        if path
    }


def locked_diff(root, base, head):
    return {path for path in changed(root, base, head) if path.lower().startswith(LOCKED)}


def move_argv(move):
    return ["git", "mv", *(["-f"] if move["replace"] else []), move["source"], move["target"]]


def gate_argv(record):
    return [
        sys.executable,
        "-B",
        "scripts/session_host.py",
        "gate",
        "--branch",
        record["branch"],
        "--full",
        *(f"--accept-finding={location}" for location in record.get("accepted", [])),
        "--allow-locked",
        *(move["target"] for move in record["moves"]),
    ]


def render(root, record):
    folders = set()
    commands = []
    for move in record["moves"]:
        source, target = move["source"], move["target"]
        plain(root, source)
        exists = plain(root, target, required=False) is not None
        if exists != move["replace"]:
            raise Refused("Replacement marker does not match the target.")
        parent = target.rsplit("/", 1)[0]
        if plain(root, parent, directory=True, required=False) is None:
            if parent.count("/") != 2 or plain(root, LOCKED.rstrip("/"), directory=True, required=False) is None:
                raise Refused("Only one new level below checks/locked is supported.")
            if parent not in folders:
                folders.add(parent)
                commands.append("mkdir " + parent)
        commands.append(" ".join(move_argv(move)))
    commands.append("Gate argv: " + json.dumps(gate_argv(record), ensure_ascii=True))
    output = "\n".join(commands)
    if len(output) > COMMAND_LIMIT:
        raise Refused("Rendered approval is too large.")
    return output


def host_env():
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith(("GIT_", "PYTHON", "PYTEST_"))}
    env.update(UV_NO_ENV_FILE="1", GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1", PYTHONDONTWRITEBYTECODE="1")
    return env


def run_quiet(argv, root, *, env, timeout):
    return tree_run.run(
        argv,
        cwd=root,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=timeout,
        shell=False,
    ).returncode


def rehearse(root, record):
    if __package__:
        from . import lesson_evidence
    else:
        import lesson_evidence

    head = record["reviewed_head"]
    # Inspect the committed tree before Git can materialize it.
    for name, (mode, _) in entries(root, head).items():
        if mode not in REGULAR or secret_path(name):
            raise Refused("Unsupported rehearsal tree.")
    with TemporaryDirectory(prefix="approved-gate-") as directory:
        copy = Path(directory).resolve() / "checkout"
        git(root, "clone", "--shared", "--no-checkout", "--template=", "--", str(root), str(copy), isolated=True)
        git(copy, "checkout", "--detach", head, isolated=True)
        for move in record["moves"]:
            (copy / move["target"]).parent.mkdir(parents=True, exist_ok=True)
            git(copy, *move_argv(move)[1:], isolated=True)
            plain(copy, move["target"])
        targets = [move["target"] for move in record["moves"]]
        argv = [sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", *targets]
        if run_quiet(argv, copy, env=host_env(), timeout=900):
            raise Refused("Moved tests failed in rehearsal.")
        if lesson_evidence.gate_lines(copy, record["base"]):
            raise Refused("Lesson evidence failed in rehearsal.")


def record_file(root, ident):
    return root / LOCAL / (ident + ".json")


def save(path, record):
    data = json.dumps(record, ensure_ascii=False).encode("utf-8")
    if len(data) > RECORD_LIMIT:
        raise Refused("Approval record is too large.")
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data + b"\n")
        except OSError:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def valid_quote(quote):
    return isinstance(quote, str) and bool(quote.strip()) and len(quote.encode("utf-8")) <= QUOTE_LIMIT


def load(root, ident):
    path = plain(root, f"{LOCAL}/{ident}.json", required=False)
    if path is None:
        raise Refused("Approval record is missing.")
    with path.open("rb") as stream:
        data = stream.read(RECORD_LIMIT + 2)
    if len(data) > RECORD_LIMIT + 1:
        raise Refused("Approval record is too large.")
    record = json.loads(data)
    if (
        not isinstance(record, dict)
        or record.keys() - {"accepted"}
        != {"id", "status", "branch", "base", "reviewed_head", "moves", "quote", "candidate", "python"}
        or not isinstance(accepted := record.get("accepted", []), list)
        or any(not isinstance(location, str) for location in accepted)
        or record["id"] != ident
        or record["python"] != sys.executable
        or not all(isinstance(record[k], str) and OID.fullmatch(record[k]) for k in ("base", "reviewed_head"))
        or record["status"] not in ("pending", "approved")
        or (record["quote"] is not None if record["status"] == "pending" else not valid_quote(record["quote"]))
        or (
            record["candidate"] is not None
            and (
                record["status"] != "approved"
                or not isinstance(record["candidate"], str)
                or not OID.fullmatch(record["candidate"])
            )
        )
    ):
        raise Refused("Invalid approval record.")
    validate_moves(record["moves"])
    return record


def ensure_store(root, ident):
    for directory in ("runs", LOCAL):
        plain(root, directory, directory=True, required=False)
    # This succeeds only for ignored, untracked names under this directory.
    git(root, "check-ignore", "--quiet", "--", f"{LOCAL}/{ident}.json")
    (root / LOCAL).mkdir(parents=True, exist_ok=True)


@contextmanager
def record_lock(root, ident):
    name = f"{LOCAL}/{ident}.lock"
    plain(root, name, required=False)
    with (root / name).open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def prepare(root, branch, moves, accepted=()):
    validate_moves(moves)
    base, head = checkout(root, branch)
    trusted_scripts(root, base)
    if locked_diff(root, base, head):
        raise Refused("Reviewed head already changes locked paths.")
    ident = uuid4().hex
    record = {
        "id": ident,
        "status": "pending",
        "branch": branch,
        "base": base,
        "reviewed_head": head,
        "moves": moves,
        "quote": None,
        "candidate": None,
        "python": sys.executable,
    }
    if accepted:
        record["accepted"] = accepted
    output = render(root, record)
    tree = entries(root, head, *(move[key] for move in moves for key in ("source", "target")))
    for move in moves:
        source, target = move["source"], move["target"]
        if tree.get(source, (None,))[0] not in REGULAR:
            raise Refused("Move source must be a committed regular file.")
        if move["replace"]:
            if tree.get(target, (None,))[0] not in REGULAR:
                raise Refused("Replacement target must be a committed regular file.")
            if tree[source] == tree[target]:
                raise Refused("Replacement would leave the locked file unchanged.")
        elif target in tree or any(name.startswith(target + "/") for name in tree):
            raise Refused("Move target already exists in the reviewed commit.")
    rehearse(root, record)
    if checkout(root, branch) != (base, head) or render(root, record) != output:
        raise Refused("Reviewed branch changed.")
    trusted_scripts(root, base)
    ensure_store(root, ident)
    save(record_file(root, ident), record)
    print(f"Pending approval {ident}\n{output}")


def verify_candidate(root, record, head):
    base, reviewed = record["base"], record["reviewed_head"]
    targets = {move["target"] for move in record["moves"]}
    sources = {move["source"] for move in record["moves"]}
    if git(root, "rev-list", "--parents", "-n", "1", head).split() != [head.encode(), reviewed.encode()]:
        raise Refused("Candidate must be one lock commit after the reviewed head.")
    if locked_diff(root, base, head) != targets or changed(root, reviewed, head) != sources | targets:
        raise Refused("Candidate changes differ from the approved moves.")
    before, after = entries(root, reviewed, *sorted(sources)), entries(root, head, *sorted(targets))
    for move in record["moves"]:
        source, target = move["source"], move["target"]
        if before.get(source) is None or before[source] != after.get(target) or after[target][0] not in REGULAR:
            raise Refused("Candidate file differs from the rehearsed source.")
        plain(root, target)


def continue_approval(root, action, ident, quote=None):
    if not ID.fullmatch(ident):
        raise Refused("Invalid approval ID.")
    load(root, ident)
    with record_lock(root, ident):
        record = load(root, ident)
        if action != "approve" and record["status"] != "approved":
            raise Refused("Approval is pending.")
        if action == "approve" and record["status"] != "pending":
            raise Refused("Approval has already been recorded.")
        base, head = checkout(root, record["branch"])
        if base != record["base"]:
            raise Refused("Approval base changed.")
        trusted_scripts(root, base)
        if action == "approve":
            if head != record["reviewed_head"]:
                raise Refused("Reviewed branch changed.")
            if not valid_quote(quote):
                raise Refused("Approval quote must contain 1 to 1024 UTF-8 bytes and non-whitespace text.")
            render(root, record)
            record.update(status="approved", quote=quote)
        else:
            if record["candidate"] not in (None, head) or (action == "execute" and record["candidate"] != head):
                raise Refused("Approval is bound to a different head or has not been bound.")
            verify_candidate(root, record, head)
            if action == "execute":
                argv = gate_argv(record)
                env = host_env()
                trusted_scripts(root, base)
            if checkout(root, record["branch"]) != (base, head):
                raise Refused("Candidate branch changed.")
            if action == "execute":
                if run_quiet(argv, root, env=env, timeout=2100):
                    raise Refused("Approved full gate failed. See the host gate reports.")
                print("Approved full gate passed.")
                return
            record["candidate"] = head
        save(record_file(root, ident), record)
        print("Approval recorded." if action == "approve" else "Candidate bound.")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "Invalid approved gate arguments.\n")


class MoveAction(argparse.Action):
    def __call__(self, parser, namespace, value, option_string=None):
        source, sep, target = value.partition(":")
        if not sep:
            parser.error("invalid move")
        namespace.moves.append({"source": source, "target": target, "replace": False})


class ReplaceAction(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if not namespace.moves or namespace.moves[-1]["replace"]:
            parser.error("invalid replacement marker")
        namespace.moves[-1]["replace"] = True


def main(argv=None, *, root=None):
    parser = Parser(description=__doc__, allow_abbrev=False)
    actions = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare", "approve", "bind", "execute"):
        sub = actions.add_parser(action, allow_abbrev=False)
        if action == "prepare":
            sub.add_argument("--branch", required=True)
            sub.add_argument("--accept-finding", action="append", default=[])
            sub.add_argument("--move", dest="moves", action=MoveAction, default=[], required=True, metavar="SRC:DST")
            sub.add_argument("--replace", action=ReplaceAction, nargs=0, help="replace target of the preceding move")
        else:
            sub.add_argument("--id", required=True)
            if action == "approve":
                sub.add_argument("--quote", required=True)
    argv = sys.argv[1:] if argv is None else argv
    args = parser.parse_args(argv)
    if args.action == "execute" and len(argv) != (2 if argv[1].startswith("--id=") else 3):
        parser.error("execute accepts one ID")
    try:
        if root is None:
            root = ROOT
            if (os.name == "nt" and root != github_base.MAIN) or Path.cwd().resolve() != root:
                raise Refused("Run the helper from trusted main.")
        if (
            root.resolve() != root
            or Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel").strip())).resolve() != root
        ):
            raise Refused("Run the helper from trusted main.")
        if args.action == "prepare":
            prepare(root, args.branch, args.moves, args.accept_finding)
        else:
            continue_approval(root, args.action, args.id, getattr(args, "quote", None))
        return 0
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError) as error:
        print(str(error) if isinstance(error, Refused) else "Approved gate checks unavailable.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
