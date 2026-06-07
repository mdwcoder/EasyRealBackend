#!/usr/bin/env bash
set -euo pipefail
rm -rf run logs .pytest_cache __pycache__
find app -type d -name __pycache__ -prune -exec rm -rf {} +
echo "Removed local runtime/cache files."
