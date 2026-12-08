#!/usr/bin/env bash
# Pide a Render que despliegue un commit concreto (deploy hook).
# La URL del hook es un secreto: se lee de RENDER_DEPLOY_HOOK_URL y nunca se imprime.
#   RENDER_DEPLOY_HOOK_URL=... ./scripts/deploy.sh <sha>
set -euo pipefail

COMMIT="${1:-${GITHUB_SHA:-}}"
: "${RENDER_DEPLOY_HOOK_URL:?Falta la variable RENDER_DEPLOY_HOOK_URL}"
: "${COMMIT:?Indica el commit a desplegar}"

echo "==> Solicitando a Render el despliegue del commit ${COMMIT:0:12}"
RESPUESTA="$(curl -sS -o /tmp/render_deploy.json -w '%{http_code}' -X POST \
  "${RENDER_DEPLOY_HOOK_URL}&ref=${COMMIT}")"

case "$RESPUESTA" in
  200) echo "Despliegue iniciado: $(cat /tmp/render_deploy.json)";;
  202) echo "Render ya tenía un despliegue en curso; este quedó en espera.";;
  *)   echo "Render respondió HTTP ${RESPUESTA}:"; cat /tmp/render_deploy.json; exit 1;;
esac
