#!/usr/bin/env bash
# Genera el artefacto: imagen Docker etiquetada con la versión y el commit.
#   ./scripts/build.sh                 -> orbita-kids-api:<VERSION> y :latest
#   IMAGE=ghcr.io/usuario/orbita-kids-api ./scripts/build.sh
set -euo pipefail
cd "$(dirname "$0")/.."

IMAGE="${IMAGE:-orbita-kids-api}"
VERSION="$(tr -d '[:space:]' < VERSION)"
COMMIT="${GIT_COMMIT:-$(git rev-parse HEAD 2>/dev/null || echo local)}"
FECHA="$(date -u +%Y-%m-%dT%H:%M:%SZ)"

echo "==> Construyendo ${IMAGE}:${VERSION} (commit ${COMMIT:0:12})"
docker build \
  --build-arg GIT_COMMIT="${COMMIT}" \
  --build-arg BUILD_DATE="${FECHA}" \
  -t "${IMAGE}:${VERSION}" \
  -t "${IMAGE}:sha-${COMMIT:0:7}" \
  -t "${IMAGE}:latest" \
  .
docker image inspect "${IMAGE}:${VERSION}" --format 'Tamaño: {{.Size}} bytes'
