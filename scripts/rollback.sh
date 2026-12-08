#!/usr/bin/env bash
# Reversión: vuelve a desplegar una versión estable anterior (un tag vX.Y.Z)
# y verifica que quedó en línea.
#   RAILWAY_TOKEN=... API_URL=https://... ./scripts/rollback.sh v1.0.0
set -euo pipefail
cd "$(dirname "$0")/.."

TAG="${1:?Indica la versión, por ejemplo v1.0.0}"
: "${API_URL:?Falta API_URL (URL pública del servicio)}"

git fetch --tags --quiet || true
COMMIT="$(git rev-list -n 1 "${TAG}")"
DIR="$(mktemp -d)/orbita-${TAG}"

echo "==> Reversión a ${TAG} (commit ${COMMIT:0:12})"
git worktree add --detach "${DIR}" "${TAG}" >/dev/null
trap 'git worktree remove --force "${DIR}" >/dev/null 2>&1 || true' EXIT

# Se despliega el código tal como estaba en ese tag.
(cd "${DIR}" && ./scripts/deploy.sh "${COMMIT}")
python3 scripts/verify_deploy.py "${API_URL}" --commit "${COMMIT}" --salida reportes/rollback.json
