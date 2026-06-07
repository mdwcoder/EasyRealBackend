#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
[ -f .env ] && set -a && source .env && set +a
SERVICE_NAME="${SERVICE_NAME:-easyrealbackend}"
if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files "$SERVICE_NAME.service" >/dev/null 2>&1; then
  systemctl status "$SERVICE_NAME" --no-pager
elif [ -f run/server.pid ] && kill -0 "$(cat run/server.pid)" >/dev/null 2>&1; then
  echo "Manual server running with PID $(cat run/server.pid)"
else
  echo "No service or manual server is running."
fi
