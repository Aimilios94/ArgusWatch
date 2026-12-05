#!/bin/sh
# The check gate from Git Bash: sh scripts/gate.sh [options] [-- pytest args]. See scripts/gate.py.
HERE="$(cd "$(dirname "$0")" && pwd)"
exec uv run --frozen --project "$HERE/.." python "$HERE/gate.py" "$@"
