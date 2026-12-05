#!/bin/sh
# Codex container start: write the clean config, mark the container ready, then idle.
# Week 3 replaces the idle step with the queue worker for coding runs.
set -eu

install -m 0600 /usr/local/lib/arguswatch/codex-config.toml "$CODEX_HOME/config.toml"
touch "$HOME/.ready"
exec sleep infinity
