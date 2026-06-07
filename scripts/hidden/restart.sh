#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] && set -a && source .env && set +a
sudo systemctl restart "${SERVICE_NAME:-easyrealbackend}"
