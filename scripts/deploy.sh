#!/usr/bin/env bash
# Despliega en Railway el código del commit actual con la CLI de Railway.
# El token de proyecto es un secreto: se lee de RAILWAY_TOKEN y nunca se imprime.
#   RAILWAY_TOKEN=... RAILWAY_SERVICE=orbita-kids-api ./scripts/deploy.sh [<sha>]
set -euo pipefail
cd "$(dirname "$0")/.."

: "${RAILWAY_TOKEN:?Falta la variable RAILWAY_TOKEN (token de proyecto de Railway)}"
SERVICIO="${RAILWAY_SERVICE:-orbita-kids-api}"
COMMIT="${1:-$(git rev-parse HEAD)}"

if ! command -v railway >/dev/null 2>&1; then
  echo "==> Instalando la CLI de Railway"
  npm install -g @railway/cli@5.2.0 >/dev/null
fi

# El servicio no recibe el historial de Git: el commit viaja en el archivo COMMIT,
# que la API muestra en /version y que la verificación compara.
echo "${COMMIT}" > COMMIT
trap 'rm -f COMMIT' EXIT

echo "==> Desplegando en Railway (servicio ${SERVICIO}, commit ${COMMIT:0:12}, v$(tr -d '[:space:]' < VERSION))"
railway up --ci --service "${SERVICIO}"
echo "Build terminado en Railway; la verificación espera a que /version muestre el commit."
