#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] && set -a && source .env && set +a
journalctl -u "${SERVICE_NAME:-easyrealbackend}" -f
