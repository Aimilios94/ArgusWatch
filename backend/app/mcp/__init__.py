"""ArgusWatch MCP application."""

import os

# FastMCP otherwise loads a dotenv file during import. Services receive settings by name.
os.environ["FASTMCP_ENV_FILE"] = os.devnull

from .server import create_app

__all__ = ["create_app"]
