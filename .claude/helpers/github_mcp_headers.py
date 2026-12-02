"""headersHelper for the GitHub MCP server in .mcp.json.

Claude Code runs this when it connects. It reads GITHUB_MCP_TOKEN from the repo's .env
and prints the auth header as JSON to Claude Code; the output never reaches the model.
It prints the token nowhere else. Nobody should run it by hand.
"""
import json
import sys
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def main() -> None:
    token = ""
    for raw in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("export "):
            line = line[len("export "):]
        key, sep, value = line.partition("=")
        if sep and key.strip() == "GITHUB_MCP_TOKEN":
            value = value.split(" #", 1)[0].strip().strip('"').strip("'")
            if value:
                token = value  # last non-empty value wins
    if not token:
        print("GITHUB_MCP_TOKEN is missing or empty in .env", file=sys.stderr)
        sys.exit(1)
    print(json.dumps({"Authorization": f"Bearer {token}"}))


main()
