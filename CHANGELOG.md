## v1.1.1 · 2026-12-08

- Título y descripción de la documentación interactiva (`/docs`) de la API del backend.

## v1.1.0 · 2026-12-08

- `/metrics` se protege con `METRICS_TOKEN` (Bearer o Basic auth) para conectarlo a Grafana Cloud.
- Tablero «Órbita Kids · API» listo para importar en Grafana Cloud y guía de configuración.

## v1.0.0 · 2026-12-08

- Primera versión estable de la API de demostración: misiones, intentos y progreso.
- Rutas operativas `/health`, `/ready`, `/version` y `/metrics`; registros en JSON.
- Pipeline de liberación y despliegue en GitHub Actions con imagen Docker en GHCR y despliegue en Railway.
