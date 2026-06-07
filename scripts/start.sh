#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
[ -f .env ] && set -a && source .env && set +a
SERVICE_NAME="${SERVICE_NAME:-easyrealbackend}"
if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files "$SERVICE_NAME.service" >/dev/null 2>&1; then
  echo "Starting service $SERVICE_NAME"
  sudo systemctl start "$SERVICE_NAME"
  exit 0
fi
mkdir -p run logs
if [ -f run/server.pid ] && kill -0 "$(cat run/server.pid)" >/dev/null 2>&1; then
  echo "Manual server already running with PID $(cat run/server.pid)"
  exit 0
fi
HOST="${API_HOST:-127.0.0.1}"
PORT="${API_PORT:-8000}"
echo "Starting manual server on $HOST:$PORT"
nohup .venv/bin/uvicorn app.main:app --host "$HOST" --port "$PORT" > logs/server.log 2>&1 &
echo $! > run/server.pid
echo "Started with PID $(cat run/server.pid). Logs: logs/server.log"
