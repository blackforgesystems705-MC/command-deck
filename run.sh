#!/usr/bin/env bash
cd "$(dirname "$0")"
if [ -x ./.venv/bin/python ]; then
  exec ./.venv/bin/python -m deck "$@"
else
  exec python3 -m deck "$@"
fi
