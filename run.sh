#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if ! python3 --version >/dev/null 2>&1; then
  echo "Python 3 is required."
  exit 1
fi

mkdir -p data
exec python3 app/server.py "$@"
