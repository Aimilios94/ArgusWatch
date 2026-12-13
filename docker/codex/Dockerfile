# ArgusWatch codex: the Codex CLI in its own container, as the non-root user `agent` (Task 0).
# Its own image, so the worker keeps its week 1 privileges: only this container gets the seccomp
# profile that lets Codex's sandbox (bubblewrap) create user namespaces. It sees only the Codex
# clone at /worktrees/codex, never C:\Projects. Same base pins as the worker image.
FROM node:24.23.0-trixie-slim AS node

FROM python:3.12.16-slim-trixie

# Latest stable on 5 Dec 2026: https://github.com/openai/codex/releases/tag/rust-v0.174.0
ARG CODEX_VERSION=0.174.0

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

# bubblewrap: Codex's Linux sandbox (Codex prefers the system bwrap over its bundled copy).
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates git ripgrep bubblewrap \
    && rm -rf /var/lib/apt/lists/*

# codex: the npm package, pinned. Updates come with a rebuild, never at run time.
RUN npm install -g "@openai/codex@${CODEX_VERSION}" && npm cache clean --force

RUN --mount=type=bind,source=wheels,target=/wheels \
    --mount=type=bind,source=wheels.lock,target=/tmp/wheels.lock \
    python -m venv /opt/checks \
    && /opt/checks/bin/python -m pip install --no-index --require-hashes --only-binary=:all: \
        --no-cache-dir --find-links=/wheels -r /tmp/wheels.lock

RUN useradd --uid 1000 --create-home --shell /bin/bash agent

# The clone is a Windows bind mount, so git sees another owner and refuses it as "dubious".
# Trust only that one path, in the root-owned system config (an agent can't widen it).
RUN git config --system --add safe.directory /worktrees/codex

ENV CODEX_HOME=/home/agent/.codex

# The managed requirements: root-owned, so no agent can loosen them. They outrank every user and
# project config: sandbox read-only or workspace-write only, file credential store, no MCP server
# (the app's own joins with item 6), no web search, .env never readable.
COPY --chown=root:root --chmod=0644 requirements.toml /etc/codex/requirements.toml
RUN chmod 0755 /etc/codex

COPY config.toml /usr/local/lib/arguswatch/codex-config.toml
COPY entrypoint.sh /usr/local/lib/arguswatch/entrypoint.sh
RUN chmod 0755 /usr/local/lib/arguswatch /usr/local/lib/arguswatch/entrypoint.sh \
    && chmod 0644 /usr/local/lib/arguswatch/codex-config.toml

USER agent
WORKDIR /worktrees/codex
ENTRYPOINT ["/usr/local/lib/arguswatch/entrypoint.sh"]
