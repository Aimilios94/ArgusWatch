#!/bin/sh
# Linux half of the check gate (PLAN v2 point 22): run pytest on the Codex clone in a throwaway
# container with no network, no cli-auth, no .env and no secrets; only the clone, read-only.
# Never in the codex container outside its sandbox. Usage, from Git Bash on the host:
#   sh scripts/linux_tests.sh <output-file> [pytest args...]
# The output file is written on the host; the exit code is pytest's.
set -u
OUT="${1:?usage: linux_tests.sh <output-file> [pytest args...]}"
shift
CLONE="C:/Worktrees/ArgusWatch-codex"
MASK="C:/Projects/ArgusWatch/docker/worker/env-mask"
MSYS_NO_PATHCONV=1 docker run --rm \
  --network none \
  --read-only --tmpfs /tmp:exec --tmpfs /home/agent:uid=1000,gid=1000 \
  --cap-drop ALL --security-opt no-new-privileges \
  --user 1000:1000 \
  --entrypoint /worktrees/codex/.venv/bin/python \
  -e HOME=/home/agent -e PYTHONDONTWRITEBYTECODE=1 \
  -v "$CLONE:/worktrees/codex:ro" \
  -v "$MASK:/worktrees/codex/.env:ro" \
  -w /worktrees/codex \
  arguswatch-codex:local \
  -m pytest -p no:cacheprovider "$@" > "$OUT" 2>&1
code=$?
tail -1 "$OUT"
exit $code
