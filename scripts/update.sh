#!/usr/bin/env bash
set -euo pipefail

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "This directory is not a Git repository. Safe updates require Git history and an upstream develop branch."
  exit 1
fi

[ -f .env ] && set -a && source .env && set +a
CUSTOM_BRANCH="${CUSTOM_BRANCH:-easyreal-custom}"
CURRENT_BRANCH="$(git branch --show-current)"

if [ -n "$(git status --porcelain)" ]; then
  echo "Uncommitted changes detected. Commit or stash them before updating."
  git status --short
  exit 1
fi

if [ "$CURRENT_BRANCH" != "$CUSTOM_BRANCH" ]; then
  echo "Switching to customization branch $CUSTOM_BRANCH"
  git checkout "$CUSTOM_BRANCH"
fi

echo "Fetching latest changes"
git fetch origin
echo "Merging origin/develop into $CUSTOM_BRANCH"
if git merge --no-ff origin/develop; then
  echo "Update merged successfully."
else
  echo "Merge conflicts detected. Resolve them, then commit the merge. No local changes were discarded."
  exit 1
fi
