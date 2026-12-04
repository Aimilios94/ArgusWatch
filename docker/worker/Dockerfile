# ArgusWatch worker: the CLIs the agents run, as the non-root user `agent`.
# Debian slim with Python 3.12, Node (for claude) and uv (for vibe). Every CLI is installed
# outside /home/agent, which is a tmpfs at run time.
FROM node:24.23.0-trixie-slim AS node

FROM python:3.12.16-slim-trixie

ARG CLAUDE_CODE_VERSION=2.1.335
ARG MISTRAL_VIBE_VERSION=3.2.1

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /usr/local/bin/
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl git ripgrep \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir "tomli-w==1.2.0"

# claude: the npm package, pinned. Updates come with a rebuild, never at run time.
RUN npm install -g "@anthropic-ai/claude-code@${CLAUDE_CODE_VERSION}" && npm cache clean --force

# vibe: uv tool install, as Mistral's installer does, into /opt instead of the home folder.
RUN UV_TOOL_DIR=/opt/uv/tools UV_TOOL_BIN_DIR=/usr/local/bin UV_PYTHON_INSTALL_DIR=/opt/uv/python \
    uv tool install "mistral-vibe==${MISTRAL_VIBE_VERSION}"

# agy: Google's installer (checksum-verified). It cannot pin a version and always fetches the
# latest release, so the build log names the version, and the worker is rebuilt only on purpose.
RUN curl -fsSL https://antigravity.google/cli/install.sh -o /tmp/agy-install.sh \
    && HOME=/tmp/agy-home bash /tmp/agy-install.sh --dir /usr/local/bin \
    && rm -rf /tmp/agy-install.sh /tmp/agy-home \
    && echo "ArgusWatch worker: agy $(agy --version) installed (unpinned)"

RUN useradd --uid 1000 --create-home --shell /bin/bash agent

# Settings the CLIs read from the environment: no telemetry, no self-updates, and no
# claude.ai connectors (they come with the Claude Pro login, not from any settings file).
ENV CLAUDE_CONFIG_DIR=/home/agent/.claude \
    DISABLE_TELEMETRY=1 \
    DISABLE_ERROR_REPORTING=1 \
    DISABLE_AUTOUPDATER=1 \
    ENABLE_CLAUDEAI_MCP_SERVERS=false \
    AGY_CLI_DISABLE_AUTO_UPDATE=true

# claude's managed settings: root-owned, so no agent can loosen them. They outrank every
# other settings file: connectors off, only the app's MCP server, permission mode fixed.
COPY --chown=root:root --chmod=0644 managed-settings.json /etc/claude-code/managed-settings.json
RUN chmod 0755 /etc/claude-code

COPY entrypoint.sh clean_settings.py /usr/local/lib/arguswatch/
RUN chmod 0755 /usr/local/lib/arguswatch/entrypoint.sh

USER agent
WORKDIR /projects
ENTRYPOINT ["/usr/local/lib/arguswatch/entrypoint.sh"]
