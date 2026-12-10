# ArgusWatch api (MVP item 7): FastAPI + the MCP server, as the non-root user `agent` (uid 1000, as in the worker).
# Built from the repo root; .dockerignore lets in only backend/, pyproject.toml, uv.lock, MAP.md and AGENTS.md.
# Code and dependencies are baked in, so nothing on the /projects mount can change what runs.
# No secrets at build time: compose passes them as environment variables at run time. No EXPOSE:
# the app listens on 8000 inside the compose network only, and compose publishes no port.
FROM python:3.12.16-slim-trixie AS base

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/

# git: the MCP git tools call it.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY MAP.md AGENTS.md ./
COPY backend ./backend

RUN useradd --uid 1000 --no-create-home --shell /usr/sbin/nologin agent

# Test stage (d5: `-m integration` inside the api container): adds the dev tools; checks/ is mounted read-only
# at run time. Never the service's image: compose builds the `api` target below.
FROM base AS test
RUN uv sync --frozen --no-install-project
USER agent

FROM base AS api
USER agent
# Migrations first (idempotent: alembic upgrade head), then the app.
CMD ["sh", "-c", "python -m backend.app.db.migrate && exec uvicorn --factory backend.app.main:app_from_env --host 0.0.0.0 --port 8000"]
