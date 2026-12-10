#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
PIDFILE="data/cybersim.pid"
if [[ -f "$PIDFILE" ]]; then
  PID="$(cat "$PIDFILE")"
  if kill -0 "$PID" 2>/dev/null; then
    kill "$PID"
    echo "Stopped CyberSim (PID $PID)."
  else
    echo "PID $PID not running."
  fi
  rm -f "$PIDFILE"
else
  echo "No PID file found."
fi
