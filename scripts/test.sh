#!/usr/bin/env bash
# Calidad y pruebas automatizadas (las mismas que corre el pipeline).
#   ./scripts/test.sh
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p reportes

echo "==> Lint (ruff)"
ruff check .
ruff format --check .

echo "==> Pruebas unitarias y de contrato (pytest)"
pytest --junitxml=reportes/pruebas.xml \
       --cov=app --cov-report=term-missing --cov-report=xml:reportes/cobertura.xml
