#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec "$PWD/python/bin/python3.11" -E -s "$PWD/start_demo.py" "$@"
