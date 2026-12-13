"""Validate shared-core inputs and render deterministic delivery files."""

import hashlib
import json
import re
import stat
import tomllib
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROLES = ("builder", "coder", "reviewer", "relay")
NAME = re.compile(r"[a-z][a-z0-9-]*")
ROSTER_FIELDS = {
    "builder": {"adapter", "default", "design_heavy", "effort"},
    "coder": {"adapter", "design", "implementation"},
    "reviewer": {"adapter", "model", "effort"},
    "relay": {"adapter", "surface", "model_from"},
}
ROLE_CAPABILITIES = {
    "builder": ("host-command", frozenset({"host-gate", "owner-approval"})),
    "coder": ("container-prompt", frozenset({"workspace-write", "isolated-launch"})),
    "reviewer": (
        "review-prompt",
        frozenset({"read-only", "isolated-worktree", "anonymous-prompt", "bounded-review", "structured-findings"}),
    ),
    "relay": ("checklist", frozenset({"read-only", "owner-approved-relay"})),
}


class CoreError(ValueError):
    """Malformed inputs or an assignment the trusted host cannot verify."""


@dataclass(frozen=True)
class Transport:
    family: str
    roles: frozenset[str]
    delivery: str
    capabilities: frozenset[str]
    efforts: frozenset[tuple[str, str]]
    models: frozenset[str]


TRUSTED_TRANSPORTS = {
    "claude-code": Transport(
        "claude",
        frozenset({"builder"}),
        *ROLE_CAPABILITIES["builder"],
        frozenset({("medium", "medium")}),
        frozenset({"Claude Sonnet 5.5", "Claude Opus 5.5"}),
    ),
    "codex-container": Transport(
        "codex",
        frozenset({"coder"}),
        *ROLE_CAPABILITIES["coder"],
        frozenset({("high", "high"), ("medium", "medium")}),
        frozenset({"gpt-6.3-astra", "gpt-6.2-sol"}),
    ),
    "vibe-worker": Transport(
        "vibe",
        frozenset({"reviewer"}),
        *ROLE_CAPABILITIES["reviewer"],
        frozenset({("script", "medium")}),
        frozenset({"Mistral Large 4"}),
    ),
    "dot-handoff": Transport("codex", frozenset({"relay"}), *ROLE_CAPABILITIES["relay"], frozenset(), frozenset()),
}


@dataclass(frozen=True)
class Assignment:
    adapter: str
    family: str
    transport: str
    model: str | None
    effort: str | None


def _read(path):
    if path.is_symlink() or path.is_junction():
        raise CoreError(f"{path.name}: linked input")
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except (OSError, ValueError) as error:
        raise CoreError(f"{path.name}: unreadable or invalid TOML") from error


def _fields(value, expected, label):
    if not isinstance(value, dict) or set(value) != expected:
        raise CoreError(f"{label}: missing or unknown fields")


def _version(data, label):
    if type(data["version"]) is not int or data["version"] != 1:
        raise CoreError(f"{label}: unsupported version")


def _word(value):
    return isinstance(value, str) and bool(value.strip()) and value == value.strip() and value.isprintable()


def _words(values, label):
    if not isinstance(values, list) or not all(_word(value) for value in values):
        raise CoreError(f"{label}: expected a list of names")
    if len(set(values)) != len(values):
        raise CoreError(f"{label}: duplicate names")
    return frozenset(values)


def _descriptor(root, adapter, role, transports):
    if not isinstance(adapter, str) or not NAME.fullmatch(adapter):
        raise CoreError(f"{role}: unsafe adapter name")
    data = _read(root / "adapters" / f"{adapter}.toml")
    _fields(
        data,
        {"version", "roles", "family", "delivery", "transport", "requires", "redact", "models", "efforts"},
        adapter,
    )
    _version(data, adapter)
    roles = _words(data["roles"], adapter)
    requires = _words(data["requires"], adapter)
    delivery, capabilities = ROLE_CAPABILITIES[role]
    transport = transports.get(data["transport"]) if _word(data["transport"]) else None
    if transport is None:
        raise CoreError(f"{adapter}: unavailable transport")
    if role not in roles or not roles <= transport.roles or data["family"] != transport.family:
        raise CoreError(f"{adapter}: unsupported role or family")
    if (
        data["delivery"] != delivery
        or delivery != transport.delivery
        or not capabilities <= requires <= transport.capabilities
    ):
        raise CoreError(f"{adapter}: unsafe delivery or capabilities")
    if not isinstance(data["models"], dict) or not data["models"].keys() <= transport.models:
        raise CoreError(f"{adapter}: unsupported transport model")
    efforts = data["efforts"]
    if not isinstance(efforts, dict) or any(
        not _word(value) or (key, value) not in transport.efforts for key, value in efforts.items()
    ):
        raise CoreError(f"{adapter}: unsupported effort mapping")
    return data


def _register_aliases(adapter, descriptor, aliases):
    for alias in _words(descriptor["redact"], adapter):
        _claim_alias(aliases, alias, descriptor["family"])
    models = {}
    for model, spellings in descriptor["models"].items():
        if not _word(model):
            raise CoreError(f"{adapter}: invalid model")
        for alias in {model} | _words(spellings, adapter):
            _claim_alias(aliases, alias, descriptor["family"])
            key = alias.casefold()
            if key in models and models[key] != model:
                raise CoreError(f"{adapter}: ambiguous model alias")
            models[key] = model
    return models


def _claim_alias(aliases, alias, family):
    if aliases.setdefault(alias.casefold(), family) != family:
        raise CoreError("model alias has conflicting families")


def _profiles(role, record):
    if role == "builder":
        return {key: (record[key], record["effort"]) for key in ("default", "design_heavy")}
    if role == "reviewer":
        return {"default": (record["model"], record["effort"])}
    if role == "relay":
        if record["surface"] != "ChatGPT" or record["model_from"] != "failover":
            raise CoreError("relay: unsupported surface or model source")
        return {"default": (None, None)}
    profiles = {}
    for key in ("design", "implementation"):
        value = record[key]
        if not _word(value) or value.count("/") != 1:
            raise CoreError(f"coder: invalid {key} profile")
        profiles[key] = tuple(value.split("/"))
    return profiles


def _assignment(adapter, descriptor, models, model, effort):
    if not _word(model) or model.casefold() not in models:
        raise CoreError(f"{adapter}: unverifiable model")
    if not _word(effort) or effort not in descriptor["efforts"]:
        raise CoreError(f"{adapter}: unsupported effort")
    return Assignment(
        adapter, descriptor["family"], descriptor["transport"], models[model.casefold()], descriptor["efforts"][effort]
    )


def _independent(assignments, author_role):
    reviewer = assignments["reviewer"].values()
    for review in reviewer:
        if any(review.model.casefold() == author.model.casefold() for author in assignments[author_role].values()):
            raise CoreError("reviewer is the author's model")
        if any(review.family == coder.family for coder in assignments["coder"].values()):
            raise CoreError("reviewer shares the coder's model family")


def load_roster(root: Path, *, transports=TRUSTED_TRANSPORTS, author_role="coder", overrides=None, redactions=None):
    """Return all role profiles, with optional task overrides checked against the same contracts.

    The trusted caller supplies the real author role and available transport contracts.
    The relay entry is a checklist handoff. Its model is supplied by the failover step.
    """
    if author_role not in {"builder", "coder"}:
        raise CoreError("unknown author role")
    overrides = {} if overrides is None else overrides
    if not isinstance(overrides, dict) or not overrides.keys() <= {"builder", "coder", "reviewer"}:
        raise CoreError("unknown override role")
    if any(not isinstance(choice, tuple) or len(choice) != 2 for choice in overrides.values()):
        raise CoreError("override must specify a model and effort")
    if root.is_symlink() or root.is_junction() or (root / "adapters").is_symlink() or (root / "adapters").is_junction():
        raise CoreError("linked core directory")
    data = _read(root / "roster.toml")
    _fields(data, {"version", *ROLES}, "roster")
    _version(data, "roster")
    aliases, assignments = {}, {}
    for role in ROLES:
        record = data[role]
        _fields(record, ROSTER_FIELDS[role], role)
        adapter = record["adapter"]
        descriptor = _descriptor(root, adapter, role, transports)
        models = _register_aliases(adapter, descriptor, aliases)
        profiles = _profiles(role, record)
        if role == "relay":
            assignments[role] = {
                "default": Assignment(adapter, descriptor["family"], descriptor["transport"], None, None)
            }
            continue
        assignments[role] = {
            profile: _assignment(adapter, descriptor, models, *choice) for profile, choice in profiles.items()
        }
        if role in overrides:
            assignments[role]["task"] = _assignment(adapter, descriptor, models, *overrides[role])
    _independent(assignments, author_role)
    if redactions is not None:
        redactions.update(aliases)
    return assignments


HEADER = re.compile(rb"<!-- generated, do not edit \| schema=1 \| sha256=[0-9a-f]{64} -->\n")
HEADING = re.compile(r"^#{1,6} ([^\n]+)$", re.MULTILINE)
CODEX_GUIDE = "docs/learning/expertise/codex.md"
REVIEWER_GUIDE = "docs/learning/expertise/reviewer.md"
REVIEW_COMMAND = "shared_core/commands/review-gate.md"
PILOT_PATHS = ("docs/prompts/codex/start-session.md", "docs/prompts/codex/end-session.md")
TASK_PATH = "docs/prompts/codex/task.md"
REVIEW_PATH = "docs/prompts/reviewer/review.md"
REVIEW_TASK = "\n\n<!-- review task -->\n\n"
REVIEW_FORMAT = "\n\n<!-- review format -->\n\n"
OUTPUT_ROLES = {
    "AGENTS.md": "builder",
    "CLAUDE.md": None,
    **dict.fromkeys(PILOT_PATHS, "coder"),
    TASK_PATH: "coder",
    REVIEW_PATH: "reviewer",
    "docs/prompts/dot/checklist.md": "relay",
    "docs/generated/claude/commands/start-session.md": "builder",
    "docs/generated/claude/commands/end-session.md": "builder",
    "docs/generated/claude/commands/review-gate.md": "builder",
}
ROUTED_OUTPUTS = {
    *PILOT_PATHS,
    TASK_PATH,
    REVIEW_PATH,
    "docs/prompts/dot/checklist.md",
}
SECTION_SOURCES = {
    "rules/agents.md",
    "roles/builder.md",
    "roles/coder.md",
    "roles/reviewer.md",
    "roles/relay.md",
    "relay/checklist.md",
    "commands/start-session.md",
    "commands/end-session.md",
    "commands/review-gate.md",
    "commands/coder/start-session.md",
    "commands/coder/end-session.md",
    "skills/index.md",
    "hooks/index.md",
    "lessons/index.md",
    "lessons/applied.md",
}


def checked_path(root, relative):
    """Resolve a declared path without following links or accepting case aliases."""
    relative_path = PurePosixPath(relative)
    if (
        relative_path.is_absolute()
        or relative_path.as_posix() != relative
        or "\\" in relative
        or ":" in relative
        or ".." in relative_path.parts
    ):
        raise CoreError(f"{relative}: unsafe path")
    path = root
    for part in relative_path.parts:
        if path.is_dir():
            matches = [entry.name for entry in path.iterdir() if entry.name.casefold() == part.casefold()]
            if matches and matches != [part]:
                raise CoreError(f"{relative}: case collision")
        path /= part
        try:
            info = path.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1):
            raise CoreError(f"{relative}: linked path")
        if getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise CoreError(f"{relative}: reparse point")
    return path


def _text(root, relative):
    path = checked_path(root, relative)
    if not path.is_file():
        raise CoreError(f"{relative}: expected regular file")
    value = path.read_text(encoding="utf-8")
    if value.startswith("\ufeff"):
        raise CoreError(f"{relative}: unexpected BOM")
    return value


def _sections(root):
    index = tomllib.loads(_text(root, "shared_core/index.toml"))
    _fields(index, {"version", "sections"}, "index")
    _version(index, "index")
    if not isinstance(index["sections"], list):
        raise CoreError("index: expected ordered sections")
    ids, by_source = set(), {}
    for entry in index["sections"]:
        _fields(entry, {"id", "source", "section", "level", "targets", "applicability"}, "section")
        key, source, selector = (entry[field] for field in ("id", "source", "section"))
        if not all(_word(value) for value in (key, source, selector)) or source not in SECTION_SOURCES:
            raise CoreError("index: invalid section or undeclared source")
        if not NAME.fullmatch(key) or key in ids:
            raise CoreError(f"{key}: invalid or repeated section ID")
        ids.add(key)
        targets = _words(entry["targets"], key)
        if not targets <= OUTPUT_ROLES.keys() - {"CLAUDE.md"}:
            raise CoreError(f"{key}: unlisted output")
        _fields(entry["applicability"], set(ROLES), key)
        if not all(_word(value) for value in entry["applicability"].values()):
            raise CoreError(f"{key}: invalid role applicability")
        if type(entry["level"]) is not int or entry["level"] not in (1, 2, 3):
            raise CoreError(f"{key}: invalid disclosure level")
        if not targets and source not in {"hooks/index.md", "lessons/index.md", "lessons/applied.md"}:
            raise CoreError(f"{key}: unreferenced active section")
        by_source.setdefault(source, []).append(selector)
    if by_source.keys() != SECTION_SOURCES:
        raise CoreError("index: unreferenced source")
    content, fragments, selected_bytes = {}, {}, {}
    for source, selectors in by_source.items():
        value = _text(root, f"shared_core/{source}")
        content[source] = value
        if selectors == ["document"]:
            fragments[source, "document"] = value
            continue
        headings = list(HEADING.finditer(value))
        titles = [heading[1] for heading in headings]
        if sorted(titles) != sorted(selectors) or len(titles) != len(set(titles)):
            raise CoreError(f"{source}: missing, ambiguous or unreferenced heading")
        for position, heading in enumerate(headings):
            end = headings[position + 1].start() if position + 1 < len(headings) else len(value)
            fragments[source, heading[1]] = value[heading.end() : end].strip("\n") + "\n"
            selected_bytes[source, heading[1]] = value[heading.start() : end].encode("utf-8")
    return index["sections"], fragments, content, selected_bytes


def _disclosure(root, entries):
    data = tomllib.loads(_text(root, "shared_core/disclosure.toml"))
    _fields(data, {"version", "commands", *ROLES}, "disclosure")
    _version(data, "disclosure")
    _fields(
        data["commands"],
        {entry["id"] for entry in entries if entry["source"].startswith("commands/")},
        "command disclosure",
    )
    for role in ROLES:
        _fields(data[role], {"always", "on_demand", "named"}, role)
        for layer in data[role].values():
            _words(layer, role)
    for key, role in data["commands"].items():
        if not isinstance(role, str) or role not in ROLES or key not in data[role]["on_demand"]:
            raise CoreError(f"{key}: invalid command disclosure role")
    return data


@dataclass(frozen=True)
class Rendered:
    data: bytes
    dependencies: tuple[str, ...]


def header_offset(body):
    if body.startswith(b"---\n"):
        end = body.find(b"\n---\n", 4)
        if end == -1:
            raise CoreError("unclosed front matter")
        return end + len(b"\n---\n")
    return 0


def delivery_digest(data):
    """Read the digest from the schema header, including after front matter."""
    try:
        match = HEADER.match(data, header_offset(data))
    except CoreError:
        return None
    return match[0].split(b"sha256=")[1][:64].decode() if match else None


def load_body(root, relative):
    """Read an installed delivery, removing its single schema header."""
    if relative not in OUTPUT_ROLES:
        raise CoreError(f"{relative}: unknown delivery")
    raw = _text(root, relative).encode("utf-8")
    offset = header_offset(raw)
    header = HEADER.match(raw, offset)
    if header is None:
        raise CoreError(f"{relative}: invalid generated header")
    body = raw[:offset] + raw[header.end() :]
    if HEADER.search(body) or not body.strip():
        raise CoreError(f"{relative}: invalid generated body")
    return body.decode("utf-8")


def load_review(root):
    guide, task_marker, task = load_body(root, REVIEW_PATH).partition(REVIEW_TASK)
    brief, format_marker, note = task.partition(REVIEW_FORMAT)
    if not task_marker or not format_marker or not all(part.strip() for part in (guide, brief, note)):
        raise CoreError(f"{REVIEW_PATH}: incomplete reviewer delivery")
    return guide + "\n", brief, note.rstrip("\n")


def _canonical(record):
    return json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _stamp(path, body, records, dependencies):
    digest = hashlib.sha256()

    def frame(value):
        digest.update(len(value).to_bytes(8, "big"))
        digest.update(value)

    raw = body.encode("utf-8")
    for value in (b"1", path.encode("utf-8"), raw, _canonical(records)):
        frame(value)
    ordered = tuple(sorted(dependencies, key=str.encode))
    for name in ordered:
        frame(name.encode("utf-8"))
        frame(dependencies[name])
    header = f"<!-- generated, do not edit | schema=1 | sha256={digest.hexdigest()} -->\n".encode()
    offset = header_offset(raw)
    data = raw[:offset] + header + raw[offset:]
    if path in PILOT_PATHS and len(data.decode("utf-8")) >= 3500:
        raise CoreError(f"{path}: rendered pilot brief must be below 3,500 characters")
    return Rendered(data, ordered)


def render_outputs(root):
    """Return all §3 files and their per-output inputs without changing the checkout."""
    if not root.is_dir() or root.resolve() != root.absolute():
        raise CoreError("checkout root must be a regular, unlinked directory")
    entries, fragments, sources, selected_bytes = _sections(root)
    disclosure = _disclosure(root, entries)
    roster = tomllib.loads(_text(root, "shared_core/roster.toml"))
    descriptors = {}
    # Validate adapter paths before the trusted roster loader opens them.
    for role in ROLES:
        row = roster.get(role)
        adapter = row.get("adapter") if isinstance(row, dict) else None
        if not isinstance(adapter, str) or not NAME.fullmatch(adapter):
            raise CoreError(f"{role}: unsafe adapter name")
        relative = f"shared_core/adapters/{adapter}.toml"
        descriptors[role] = (relative, _text(root, relative).encode("utf-8"))
    load_roster(root / "shared_core")

    outputs = {}
    for path, role in OUTPUT_ROLES.items():
        selected = [entry for entry in entries if path in entry["targets"]]
        if role is None:
            outputs[path] = _stamp(path, "@AGENTS.md\n", {}, {})
            continue
        if not selected:
            raise CoreError(f"{path}: missing indexed sections")
        ids = {entry["id"] for entry in selected}
        guide = {"coder": CODEX_GUIDE, "reviewer": REVIEWER_GUIDE}.get(role)
        layer_items = ids | ({guide} if guide else set())
        layers = {layer: [item for item in values if item in layer_items] for layer, values in disclosure[role].items()}
        commands = {key: value for key, value in disclosure["commands"].items() if key in ids}
        index = {"version": 1, "sections": selected}
        delivery = {"version": 1, role: layers, "commands": commands}
        dependencies = {
            "shared_core/index.toml": _canonical(index),
            "shared_core/disclosure.toml": _canonical(delivery),
        }
        parts = []
        for entry in selected:
            source, selector = entry["source"], entry["section"]
            fragment = fragments[source, selector]
            dependency = (
                selected_bytes[source, selector] if source == "skills/index.md" else sources[source].encode("utf-8")
            )
            dependencies[f"shared_core/{source}"] = dependency
            if source != "skills/index.md":
                parts.append(fragment if selector != "builder" else "## Builder duties\n\n" + fragment)
        if path in ROUTED_OUTPUTS:
            dependencies["shared_core/roster.toml"] = _canonical({"version": 1, role: roster[role]})
            relative, adapter = descriptors[role]
            dependencies[relative] = adapter
        if role == "reviewer":
            expertise = _text(root, REVIEWER_GUIDE)
            dependencies[REVIEWER_GUIDE] = expertise.encode("utf-8")
            dependencies[REVIEW_COMMAND] = sources["commands/review-gate.md"].encode("utf-8")
            if [entry["id"] for entry in selected] != ["reviewer-duties", "reviewer-format"]:
                raise CoreError(f"{path}: expected the reviewer task and format in order")
            brief, note = (part.rstrip("\n") for part in parts)
            body = expertise.rstrip("\n") + REVIEW_TASK + brief + REVIEW_FORMAT + note + "\n"
        elif len(parts) == 1:
            body = parts[0]
        else:
            body = "\n\n".join(part.rstrip("\n") for part in parts) + "\n"
        outputs[path] = _stamp(path, body, {"index": index, "disclosure": delivery}, dependencies)
    return outputs
