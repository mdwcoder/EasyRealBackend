#!/usr/bin/env bash
set -euo pipefail
[ -f .env ] && set -a && source .env && set +a
systemctl status "${SERVICE_NAME:-easyrealbackend}" --no-pager
