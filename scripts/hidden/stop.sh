#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] && set -a && source .env && set +a
sudo systemctl stop "${SERVICE_NAME:-easyrealbackend}"
