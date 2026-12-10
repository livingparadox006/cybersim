#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
mkdir -p data
PIDFILE="data/cybersim.pid"
if [[ -f "$PIDFILE" ]] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  echo "Already running (PID $(cat "$PIDFILE"))."
  exit 0
fi
setsid nohup python3 -u app/server.py </dev/null >> data/run.log 2>&1 &
echo $! > "$PIDFILE"
echo "Started CyberSim (PID $!). Open http://127.0.0.1:8123"
