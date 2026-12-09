#!/bin/sh
# Linux half of the check gate (PLAN v2 point 22): run pytest on a checkout in a throwaway container with no
# network, no cli-auth, no .env and no secrets; only the checkout, read-only. Never in the codex container outside
# its sandbox. Usage, from Git Bash on the host:
#   sh scripts/linux_tests.sh <output-file> [pytest args...]
# Optional environment (scripts/gate.py sets them):
#   ARGUS_CHECKOUT  the checkout to test (default: the Codex clone C:/Worktrees/ArgusWatch-codex)
#   ARGUS_VENV      its Linux venv folder (default: .venv; worktrees use .venv-linux)
# The output file is written on the host; the exit code is pytest's.
set -u
OUT="${1:?usage: linux_tests.sh <output-file> [pytest args...]}"
shift
CLONE="${ARGUS_CHECKOUT:-C:/Worktrees/ArgusWatch-codex}"
VENV="${ARGUS_VENV:-.venv}"
case "$VENV" in
  .venv | .venv-linux) ;;
  *) echo "linux_tests.sh: ARGUS_VENV must be .venv or .venv-linux" >&2; exit 2 ;;
esac
MASK="C:/Projects/ArgusWatch/docker/worker/env-mask"
# Hide a checkout's .env behind the empty mask; a checkout without one (worktrees) needs no mask, and a read-only
# mount can't take a new mount point.
# Each run labels its container with its own id (gate.py sets ARGUS_GATE_ID), so a timeout cleanup removes
# only that container. Without the variable the id is unique to this run, never shared.
GATE_ID="${ARGUS_GATE_ID:-$$-$(date +%s)}"
MASKV=""
if [ -e "$CLONE/.env" ]; then
  [ -f "$MASK" ] || { echo "linux_tests.sh: env mask missing at $MASK; refusing to mount the checkout" >&2; exit 2; }
  MASKV="$MASK:/worktrees/codex/.env:ro"
fi
MSYS_NO_PATHCONV=1 docker run --rm --label "arguswatch.gate=$GATE_ID" \
  --network none \
  --read-only --tmpfs /tmp:exec --tmpfs /home/agent:uid=1000,gid=1000 \
  --cap-drop ALL --security-opt no-new-privileges \
  --user 1000:1000 \
  --entrypoint "/worktrees/codex/$VENV/bin/python" \
  -e UV_NO_ENV_FILE=1 -e HOME=/home/agent -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$CLONE:/worktrees/codex:ro" \
  ${MASKV:+-v "$MASKV"} \
  -w /worktrees/codex \
  arguswatch-codex:local \
  -m pytest -p no:cacheprovider "$@" > "$OUT" 2>&1
code=$?
tail -1 "$OUT"
exit $code
