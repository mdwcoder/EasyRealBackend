#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] && set -a && source .env && set +a
sudo systemctl start "${SERVICE_NAME:-easyrealbackend}"
