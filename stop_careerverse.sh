#!/usr/bin/env bash
# Stops background CareerVerse frontend & backend processes cleanly.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$ROOT_DIR/.runtime_logs"

for port in 8000 5173; do
  PIDS="$(lsof -ti :$port 2>/dev/null || true)"
  if [ -n "$PIDS" ]; then
    kill $PIDS 2>/dev/null || true
    echo "Stopped process(es) on port $port."
  else
    echo "Nothing running on port $port."
  fi
done

rm -f "$LOG_DIR/backend.pid" "$LOG_DIR/frontend.pid"
echo "CareerVerse servers stopped. (PostgreSQL service remains managed by Homebrew.)"
