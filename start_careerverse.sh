#!/usr/bin/env bash
# =====================================================================
# CareerVerse One-Command Background Launcher
# Starts PostgreSQL, FastAPI (port 8000), and Vite React (port 5173)
# detached with `nohup` so you can safely CLOSE Terminal afterward!
# =====================================================================
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
LOG_DIR="$ROOT_DIR/.runtime_logs"
mkdir -p "$LOG_DIR"

echo "1/3 Ensuring PostgreSQL 16 service is running..."
if command -v brew >/dev/null 2>&1; then
  brew services start postgresql@16 >/dev/null 2>&1 || true
fi

echo "2/3 Starting FastAPI backend on http://127.0.0.1:8000 ..."
if lsof -ti :8000 >/dev/null 2>&1; then
  echo "    Backend already listening on port 8000."
else
  cd "$ROOT_DIR/backend"
  nohup "$ROOT_DIR/backend/.venv/bin/uvicorn" app.main:app --host 127.0.0.1 --port 8000 \
    > "$LOG_DIR/backend.log" 2>&1 &
  echo $! > "$LOG_DIR/backend.pid"
  sleep 2
fi

echo "3/3 Starting React frontend on http://localhost:5173 ..."
if lsof -ti :5173 >/dev/null 2>&1; then
  echo "    Frontend already listening on port 5173."
else
  cd "$ROOT_DIR/frontend"
  nohup npm run dev -- --host localhost --port 5173 \
    > "$LOG_DIR/frontend.log" 2>&1 &
  echo $! > "$LOG_DIR/frontend.pid"
  sleep 2
fi

echo ""
echo "CareerVerse is running in the background!"
echo "  App URL : http://localhost:5173"
echo "  API Docs: http://127.0.0.1:8000/docs"
echo "  Logs    : $LOG_DIR/"
echo ""
echo "You can safely close this Terminal window."
echo "To stop servers later, run: ./stop_careerverse.sh"
