#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
[ -f .env ] && set -a && source .env && set +a
SERVICE_NAME="${SERVICE_NAME:-easyrealbackend}"
if command -v systemctl >/dev/null 2>&1 && systemctl list-unit-files "$SERVICE_NAME.service" >/dev/null 2>&1; then
  journalctl -u "$SERVICE_NAME" -f
else
  touch logs/server.log
  tail -f logs/server.log
fi
