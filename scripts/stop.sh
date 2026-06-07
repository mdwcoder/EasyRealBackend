#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
[ -f .env ] && set -a && source .env && set +a
SERVICE_NAME="${SERVICE_NAME:-easyrealbackend}"
if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files "$SERVICE_NAME.service" >/dev/null 2>&1; then
  echo "Stopping service $SERVICE_NAME"
  sudo systemctl stop "$SERVICE_NAME"
  exit 0
fi
if [ -f run/server.pid ] && kill -0 "$(cat run/server.pid)" >/dev/null 2>&1; then
  kill "$(cat run/server.pid)"
  rm -f run/server.pid
  echo "Manual server stopped"
else
  echo "No manual server PID found. If you started uvicorn directly, stop that process manually."
fi
