"""Build a Codex or Vibe prompt: expertise file first, then the brief and attachments.

    uv run python scripts/build_prompt.py --for codex BRIEF --out PROMPT [--code FILE ...]
    uv run python scripts/build_prompt.py --for reviewer|judge BRIEF --out PROMPT --key KEY.json
        [--attach FILE ...] [--code FILE ...]

codex     -> docs/learning/expertise/codex.md
reviewer  -> docs/learning/expertise/reviewer.md   (anonymous)
judge     -> docs/learning/expertise/reviewer.md   (anonymous)

Anonymous prompts replace model and tool names with "Model A", "Model B", ... (one letter per family, in order of
first appearance) in the guide, the brief and every --attach file, including hyphenated, slashed, dotted and plural
spellings, and save the letter key to --key (keep it in the run folder; never put it in a prompt). The build fails if
any name is left in those parts. --code files (diffs, source) are copied verbatim: renaming identifiers such as
`.claude` would change the code under review.
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPERTISE = {
    "codex": ROOT / "docs/learning/expertise/codex.md",
    "reviewer": ROOT / "docs/learning/expertise/reviewer.md",
    "judge": ROOT / "docs/learning/expertise/reviewer.md",
}
MAX_EXPERTISE_LINES = 40
MAX_EXPERTISE_CHARS = 3_000

# Family -> name patterns (case-insensitive, whole words). Longer names first so "Claude Code" wins over "Claude".
FAMILIES = {
    "claude": [r"claude code", r"claude", r"anthropic", r"opus", r"sonnet", r"haiku", r"fable"],
    "codex": [r"codex", r"chatgpt", r"openai", r"gpt-[\w.\-]*\w", r"gpt", r"astra", r"sol"],
    "vibe": [r"mistral vibe", r"vibe", r"mistral", r"devstral"],
}
# Any non-letter/digit is a boundary, so hyphenated, slashed and dotted spellings (`mistral-vibe`, `.claude`) and
# plurals or possessives are replaced too. Anonymous prompts are prose; code goes in verbatim through --code.
_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:"
    + "|".join(f"(?P<{family}>{'|'.join(names)})" for family, names in FAMILIES.items())
    + r")s?(?![A-Za-z0-9])",
    re.IGNORECASE,
)
# The leak check is broader than the replacer: any of these as a substring fails the build.
_LEAK_WORDS = (
    "claude",
    "anthropic",
    "opus",
    "sonnet",
    "haiku",
    "codex",
    "chatgpt",
    "openai",
    "gpt-",
    "astra",
    "vibe",
    "mistral",
    "devstral",
)


class PromptError(Exception):
    pass


def check_expertise(path: Path) -> str:
    return bounded_expertise(path.read_text(encoding="utf-8"), path.name)


def bounded_expertise(text: str, name: str) -> str:
    lines = len(text.splitlines())
    if lines > MAX_EXPERTISE_LINES or len(text) > MAX_EXPERTISE_CHARS:
        raise PromptError(
            f"{name}: {lines} lines / {len(text)} chars, cap {MAX_EXPERTISE_LINES} / {MAX_EXPERTISE_CHARS}"
        )
    return text


def anonymize(text: str, key: dict[str, str], pattern=_PATTERN) -> str:
    """Replace model and tool names with stable letters; `key` maps family -> label and is updated in place."""

    def label(match: re.Match) -> str:
        family = match.lastgroup.split("_", 1)[0]
        if family not in key:
            key[family] = f"Model {chr(ord('A') + len(key))}"
        return key[family]

    return pattern.sub(label, text)


def leaks(text: str) -> list[str]:
    lowered = text.lower()
    found = {word for word in _LEAK_WORDS if word in lowered}
    return sorted(found | {match.group(0).lower() for match in _PATTERN.finditer(text)})


def build(role: str, brief: str, attach: list[str], code: list[str]) -> tuple[str, dict[str, str]]:
    if role not in EXPERTISE:
        raise PromptError(f"unknown role {role!r}")
    return assemble(role, check_expertise(EXPERTISE[role]), brief, attach, code)


def assemble(role, expertise, brief, attach, code, *, aliases=None):
    key: dict[str, str] = {}
    anonymous = role != "codex"
    pattern = _PATTERN
    if anonymous:
        spellings = sorted((aliases or {}).items(), key=lambda pair: -len(pair[0]))
        groups = "|".join(
            f"(?P<{family}_{index}>{re.escape(alias)})"
            for index, (alias, family) in enumerate(spellings)
            if not (match := _PATTERN.fullmatch(alias)) or match.lastgroup != family
        )
        if groups:
            pattern = re.compile(
                r"(?<![A-Za-z0-9])(?:" + groups + r")s?(?![A-Za-z0-9])|" + _PATTERN.pattern, re.IGNORECASE
            )
        expertise = anonymize(expertise, key, pattern)
        brief = anonymize(brief, key, pattern)
        attach = [anonymize(text, key, pattern) for text in attach]
    parts = ["## Guide (read first)\n", expertise.rstrip(), "\n\n## Task\n", brief.rstrip()]
    for text in attach:
        parts += ["\n\n## Attached\n", text.rstrip()]
    for text in code:
        parts += ["\n\n## Code (verbatim)\n", text]
    prompt = "".join(parts) + "\n"
    if anonymous:
        prose = "".join(parts[: len(parts) - 2 * len(code)])
        named = sorted(set(leaks(prose)) | {match.group(0).lower() for match in pattern.finditer(prose)})
        if named:
            raise PromptError(f"model names left in the anonymous part: {', '.join(named)}")
    return prompt, {label: family for family, label in key.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--for", dest="role", required=True, choices=sorted(EXPERTISE))
    parser.add_argument("brief", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--key", type=Path)
    parser.add_argument("--attach", type=Path, action="append", default=[])
    parser.add_argument("--code", type=Path, action="append", default=[])
    args = parser.parse_args(argv)
    if args.role != "codex" and args.key is None:
        parser.error("--key is required for anonymous prompts")
    try:
        brief = args.brief.read_text(encoding="utf-8")
        if args.role == "codex":
            # Import only at the task entry point. Low-level callers supply their own brief.
            if __package__:
                from .shared_core import TASK_PATH, load_body
            elif __name__ == "__main__":
                from shared_core import TASK_PATH, load_body
            else:
                from scripts.shared_core import TASK_PATH, load_body

            brief = load_body(ROOT, TASK_PATH).rstrip() + "\n\n" + brief
        prompt, key = build(
            args.role,
            brief,
            [path.read_text(encoding="utf-8") for path in args.attach],
            [path.read_text(encoding="utf-8") for path in args.code],
        )
    except (OSError, ValueError, PromptError) as error:
        print(f"build_prompt: {error}", file=sys.stderr)
        return 1
    args.out.write_text(prompt, encoding="utf-8", newline="\n")
    if args.key is not None:
        args.key.write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{args.out} ({len(prompt)} chars){'; key ' + str(args.key) if args.key else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
