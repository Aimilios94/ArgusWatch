"""Compare candidate shared-core data using the trusted renderer."""

import json
import re
from dataclasses import dataclass

if __package__:
    from .generate_core import existing_bytes, obsolete_outputs
    from .shared_core import OUTPUT_ROLES, checked_path, delivery_digest, render_outputs
else:
    from generate_core import existing_bytes, obsolete_outputs

    from shared_core import OUTPUT_ROLES, checked_path, delivery_digest, render_outputs

EVIDENCE = "core-result.json"
REQUIRE_FLAG = "--internal-core-run"
INSTALL_PREFIX = "docs/generated/claude/commands/"
DIGEST = re.compile(r"[a-f0-9]{64}")


@dataclass(frozen=True)
class Drift:
    role: str
    path: str
    reason: str
    pending: bool = False
    expected: str | None = None
    actual: str | None = None

    def line(self):
        state = "OWNER PENDING" if self.pending else "STALE"
        hashes = ""
        if self.reason == "hash":
            hashes = f" expected={self.expected[:8]} actual={self.actual[:8]}"
        action = " action=migrate_shared_core.ps1" if self.pending else ""
        return f"CORE {state} role={self.role} path={self.path}{hashes} reason={self.reason}{action}"

    def diagnostic(self):
        if self.reason == "obsolete":
            repair = "Explicitly remove the obsolete output."
        elif self.pending:
            repair = "Reinstall the verified command with migrate_shared_core.ps1."
        else:
            repair = "Regenerate with generate_core.py --write."
        return f"{self.line()} {repair}"


@dataclass(frozen=True)
class Check:
    digests: dict[str, str]
    drift: tuple[Drift, ...] = ()
    invalid: bool = False

    def record(self):
        pending = sum(item.pending for item in self.drift)
        return {
            "status": "FAIL" if self.invalid or self.drift else "PASS",
            "checked": len(self.digests),
            "stale": len(self.drift) - pending,
            "pending": pending,
            "digests": self.digests,
        }

    def diagnoses(self):
        if self.invalid:
            return ["CORE INVALID shared-core inputs or paths; verify the declared sources and checkout."]
        return [item.diagnostic() for item in self.drift]


def status_line(record):
    return "CORE {status} checked={checked} stale={stale} pending={pending}".format(**record)


def compare(root, *, installed=True):
    """Check all tracked outputs and, by default, each installed command."""
    try:
        outputs = render_outputs(root)
        drift = [Drift("unassigned", path, "obsolete") for path in obsolete_outputs(root)]
        digests = {path: delivery_digest(output.data) for path, output in outputs.items()}
        for path, output in outputs.items():
            targets = [(path, False)]
            if installed and path.startswith(INSTALL_PREFIX):
                targets.append((".claude/commands/" + path.removeprefix(INSTALL_PREFIX), True))
            for target, pending in targets:
                old = existing_bytes(checked_path(root, target))
                if old == output.data:
                    continue
                actual = delivery_digest(old) if old is not None else None
                expected = digests[path]
                reason = "body" if actual == expected else "hash"
                if actual is None:
                    reason = "missing" if old is None else "header"
                drift.append(Drift(OUTPUT_ROLES[path] or "builder", target, reason, pending, expected, actual))
        return Check(digests, tuple(sorted(drift, key=lambda item: (item.role, item.path))))
    except (OSError, ValueError):
        return Check({}, invalid=True)


def read_evidence(path, commit, invocation):
    """Accept only a result for this head and invocation with a coherent shape."""
    try:
        with path.open("rb") as stream:
            data = stream.read(8193)
        if len(data) > 8192:
            return None
        evidence = json.loads(data)
        if not isinstance(evidence, dict) or set(evidence) != {"commit", "invocation", "core"}:
            return None
        if evidence["commit"] != commit or evidence["invocation"] != invocation:
            return None
        record = evidence["core"]
        if not isinstance(record, dict) or set(record) != {"status", "checked", "stale", "pending", "digests"}:
            return None
        checked, stale, pending = (record[key] for key in ("checked", "stale", "pending"))
        if any(type(value) is not int or value < 0 for value in (checked, stale, pending)):
            return None
        digests = record["digests"]
        if not isinstance(digests, dict) or checked != len(digests):
            return None
        if record["status"] == "FAIL" and (checked, stale, pending) == (0, 0, 0):
            return record
        if set(digests) != OUTPUT_ROLES.keys() or not all(
            isinstance(value, str) and DIGEST.fullmatch(value) for value in digests.values()
        ):
            return None
        if record["status"] != ("FAIL" if stale or pending else "PASS"):
            return None
        return record
    except (OSError, ValueError, RecursionError):
        return None
