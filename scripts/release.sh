#!/usr/bin/env bash
# Prepara una liberación: actualiza VERSION, crea el commit y el tag vX.Y.Z.
# Al subir el tag, el pipeline construye, prueba, despliega y verifica.
#   ./scripts/release.sh 1.1.0 "Descripción del cambio"
set -euo pipefail
cd "$(dirname "$0")/.."

NUEVA="${1:?Indica la versión nueva, por ejemplo 1.1.0}"
NOTA="${2:-Liberación ${NUEVA}}"
[[ "$NUEVA" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "Usa el formato X.Y.Z"; exit 1; }
git diff --quiet || { echo "Hay cambios sin commit; guárdalos primero."; exit 1; }
git rev-parse "v${NUEVA}" >/dev/null 2>&1 && { echo "El tag v${NUEVA} ya existe"; exit 1; }

echo "${NUEVA}" > VERSION
FECHA="$(date +%Y-%m-%d)"
{ printf '## v%s · %s\n\n- %s\n\n' "$NUEVA" "$FECHA" "$NOTA"; cat CHANGELOG.md; } > CHANGELOG.tmp
mv CHANGELOG.tmp CHANGELOG.md

git add VERSION CHANGELOG.md
git commit -m "release: v${NUEVA}"
git tag -a "v${NUEVA}" -m "${NOTA}"
echo "Listo. Para liberar: git push origin main --follow-tags"
