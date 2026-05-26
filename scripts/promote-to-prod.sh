#!/usr/bin/env bash
# Promote current dev-repo main to quanlytro-prod.
#
# Requires:
#   - env var PROD_REPO (path to locally cloned quanlytro-prod)
#   - clean working tree
#
# Produces a single commit on prod/main with a versioned tag.
set -euo pipefail

: "${PROD_REPO:?set PROD_REPO to a local clone of quanlytro-prod}"

if [ -n "$(git status --porcelain)" ]; then
  echo "error: working tree not clean" >&2
  exit 1
fi

DEV_ROOT="$(git rev-parse --show-toplevel)"
VERSION="v$(date +%Y.%m.%d)-$(git rev-parse --short HEAD)"

cd "$PROD_REPO"
git checkout main
git pull --ff-only || true

# Wipe everything except .git
find . -mindepth 1 -maxdepth 1 ! -name ".git" -exec rm -rf {} +

# Copy from dev, excluding dev-only artifacts
rsync -a \
  --exclude ".git" \
  --exclude "docker-compose.yml" \
  --exclude ".env.dev" \
  --exclude ".env.dev.example" \
  --exclude "Backend/uploads/*" \
  --exclude "Backend/tmpnode" \
  --exclude "graphify-out" \
  --exclude "services/mqtt-broker/Code_esp32" \
  --exclude "**/__pycache__" \
  --exclude "run-claude.bat" \
  --exclude "run-project.bat" \
  --exclude "run-project.ps1" \
  "$DEV_ROOT/" ./

# Rename prod compose to the default name Dokploy picks up
mv docker-compose.prod.yml docker-compose.yml

git add -A
git commit -m "release: $VERSION" || { echo "nothing to promote"; exit 0; }
git tag "$VERSION"
git push origin main --tags
echo "promoted $VERSION"
