#!/usr/bin/env bash
# Levanta el entorno de liberación en local (mismo contenedor que en Railway).
#   cp .env.example .env    # una sola vez
#   ./scripts/run_local.sh  -> http://localhost:8000/docs
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || { echo "Falta .env: copia .env.example a .env"; exit 1; }
IMAGE="${IMAGE:-orbita-kids-api}"
docker rm -f orbita-kids-api >/dev/null 2>&1 || true
docker run -d --name orbita-kids-api --env-file .env -e PORT=8000 -p 8000:8000 "${IMAGE}:latest"
echo "Esperando a que responda /health…"
for _ in $(seq 1 30); do
  if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
    echo "API en línea: http://localhost:8000/docs"
    exit 0
  fi
  sleep 1
done
echo "La API no respondió; registros del contenedor:"
docker logs orbita-kids-api
exit 1
