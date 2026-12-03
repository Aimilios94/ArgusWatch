#!/bin/sh
# Worker start: rewrite clean CLI settings, mark the container ready, then idle.
# Week 3 replaces the idle step with the queue worker.
set -eu

python3 /usr/local/lib/arguswatch/clean_settings.py
touch "$HOME/.ready"
exec sleep infinity
