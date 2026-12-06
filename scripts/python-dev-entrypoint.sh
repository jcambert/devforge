#!/bin/sh
set -eu
python3 /opt/devforge/seed-extensions.py
exec /usr/bin/entrypoint.sh "$@"
