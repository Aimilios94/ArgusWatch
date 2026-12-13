# Brief: pytest and Ruff inside the Codex container

Branch `feat/codex-container-checks`, from `github/master` (1110cd7). Coder: Codex GPT-6.2 Sol, medium.

## Goal

Codex runs its own tests and Ruff in its container, so a lint or test failure is fixed before the coder stops.
Baseline: phases 4a.2 to 4a.4 each needed a fix after the coder finished (3 of 3, `docs/learning/seeds.md`).

## Limits

* "No network" means the Codex **sandbox**, where every command Codex runs is executed. The container itself keeps
  its network, because Codex reaches its model over it. This change adds no network setting, mount, port or
  capability: `docker-compose.yml`, `requirements.toml`, `config.toml` and `seccomp-codex.json` stay unchanged.
* The sandbox refuses every socket, so some async tests and `TestClient` tests hang there. Codex runs the tests of
  its own change under `timeout`, lists what it left out, and never reports those as passed. Skipping them
  automatically is not in this PR.
* You have no network: do not run `pip`, `uv sync`, `uv run` or `docker`. Do not commit, never read `.env`, do not
  touch `checks/locked/`, `.claude/` or `.vibe/`, add no AI attribution lines.

* Never run `scripts/codex_image.ps1`, not even its dry run.

## What Codex writes

Keep the commits separate by part; the builder commits.

### Part A: the container checks

1. `docker/codex/wheels.lock`: a requirements file with every runtime and dev dependency from `uv.lock`, each with an
   exact version and sha256 hashes. Generate it with
   `UV_CACHE_DIR=/tmp/uv uv export --frozen --all-groups --no-emit-project --offline`. Never write a hash by hand.
2. `docker/codex/Dockerfile`: a venv at `/opt/checks`, owned by root, installed from the local folder `wheels/` with
   `--no-index --require-hashes --only-binary=:all:`. The wheels must not stay in a layer (use a build bind mount).
   Nothing else in the image changes.
3. `.gitignore`: ignore `docker/codex/wheels/`.
4. `scripts/codex_image.ps1`, run by name on the host, Windows PowerShell 5.1:
   * `-DryRun` (optional `-Root`; the default is the script's own checkout, so run it from inside a temporary copy): downloads the wheels into the copy and checks every hash. It tags, builds and
     restarts nothing.
   * No switch: tags the current image `arguswatch-codex:pre-checks` (it refuses to overwrite that tag), downloads the
     wheels in a throwaway `python:3.12.16-slim-trixie` container (`pip download --require-hashes
     --only-binary=:all:`), runs `docker compose build codex`, recreates only the `codex` service.
   * `-Revert`: retags `pre-checks` as `local` and recreates `codex` without building.
   * Stops at the first failed command, checking `$LASTEXITCODE` after each native call.
5. Proposed tests in `checks/proposed/codex_container_checks/`:
   * static (runs anywhere): `wheels.lock` matches `uv.lock` (same names, versions and hashes); the Dockerfile
     installs with the three flags; the compose `codex` service gains no network setting;
   * script (Windows): the dry run on a temporary copy, with a fake `docker` on PATH, never calls tag, build or up;
     a failed download stops the script;
   * live (`-m integration`, after the rebuild): inside `codex sandbox`, `/opt/checks/bin/ruff --version` works,
     pytest runs a one-test file, and a connection from `/opt/checks/bin/python` to the internet fails;
     `/opt/checks` is not writable by `agent`.
6. `MAP.md`, `docs/PLAN.md` (one short line by point 55) and `docs/learning/expertise/codex.md`: in the container use
   `/opt/checks/bin/python -m pytest <files>` and `/opt/checks/bin/ruff`; rebuild with the script after `uv.lock`
   changes. A plain `docker compose build codex` now needs `wheels/`, so the script is the way to build.

### Part B: harvest_check.py console crash

One line in `main` of `scripts/harvest_check.py` so a character the cp1253 console cannot print no longer crashes it,
plus one test in `checks/proposed/codex_container_checks/`. If it needs more than one line, leave it and report why.

### Part C: the hard-stop line

Add to `shared_core/roles/builder.md`: "When the owner says \"before X, show me Y\", stop there: show Y and do not
start X until the owner answers." Then rewrite the generated files from `scripts/shared_core.py` `render_outputs`
(expected to change: `AGENTS.md`). No hand edit to a generated file. List every file that changed.

### Part D: the 4b trend rule

In `docs/plans/step4_shared_core_design.md`, the `pr-trend` row: the alarm compares like with like (per PR, or per
session of the same kind), never a five-PR session against single runs.

The builder adds the #53 review row to `docs/learning/routing.md` (Mistral Large 4 medium, no findings, 30,179
tokens, 42.98 s).

## After Codex stops

1. Vibe (Mistral Large 4, medium) reviews the diff and the proposed tests.
2. Codex (Sol, medium) runs the mutation check on the proposed tests (AGENTS rule 20).
3. The builder shows the script, then shows the owner its dry run on a temporary copy on the host. The owner runs the
   real rebuild by name.
4. Live checks: the new ones and the existing `checks/locked/codex/` integration tests, including
   `test_sandbox_has_no_network`. Command: `$env:ARGUS_REQUIRE_LIVE='1'; uv run pytest -m integration -k "container_live or codex_fence_live"` (13 passed; with the variable an unreachable container fails instead of skipping; then `Remove-Item Env:ARGUS_REQUIRE_LIVE`).
5. Lock (one approval listing each `git mv`), host gate, PR. The owner merges.

A move to GPT-6.2 Astra after 2 failed gates needs the owner's OK first.

## Learning hook

* **Records:** for each Codex run, "pytest in container: yes/no", "Ruff in container: yes/no" and the fix rounds, in
  its `docs/learning/routing.md` row.
* **Measured:** at `/end-session`, fix rounds after the change against the baseline; the result goes in
  `docs/learning/process.md` and the seeds row.
* **Reviewed by:** Dot's 5-day review.
* **Reverted by:** `scripts\codex_image.ps1 -Revert` (previous image tag), then revert the PR.

## Surfaces (AGENTS rule 26)

* **Codex:** runs the checks in its container.
* **Claude Code:** unchanged; still runs review and the host gate, which stays the only gate.
* **Vibe:** unchanged; reviews the diff.
* **Dot:** unchanged; reads the new routing columns in the 5-day review.
* The hard-stop line applies to whoever is builder (Claude Code, or Codex when leading).
