#!/usr/bin/env bash
# Reversión: vuelve a desplegar una versión estable anterior (un tag vX.Y.Z)
# y verifica que quedó en línea.
#   RENDER_DEPLOY_HOOK_URL=... API_URL=https://... ./scripts/rollback.sh v1.0.0
set -euo pipefail
cd "$(dirname "$0")/.."

TAG="${1:?Indica la versión, por ejemplo v1.0.0}"
: "${API_URL:?Falta API_URL (URL pública del servicio)}"

git fetch --tags --quiet || true
COMMIT="$(git rev-list -n 1 "${TAG}")"
echo "==> Reversión a ${TAG} (commit ${COMMIT:0:12})"
./scripts/deploy.sh "${COMMIT}"
python3 scripts/verify_deploy.py "${API_URL}" --commit "${COMMIT}" --salida reportes/rollback.json
