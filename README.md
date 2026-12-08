# Órbita Kids · API de demostración

API REST que sirve los datos de la app móvil **Órbita Kids** (misiones, intentos y progreso del
estudiante). Es la unidad desplegable del trabajo final de *Gestión del Proceso de Desarrollo de
Software* (opción B: API del backend).

> **Alcance.** El backend real del proyecto todavía no existe; esta API implementa el contrato que
> usa la app con **datos de demostración en memoria** (sin base de datos). El trabajo se centra en el
> proceso de liberación, despliegue, verificación y monitoreo, no en las funciones.

| | |
|---|---|
| Versión | ver [`VERSION`](VERSION) y [`CHANGELOG.md`](CHANGELOG.md) |
| Tecnología | Python 3.12 · FastAPI · Uvicorn · Docker |
| Pipeline | GitHub Actions ([`ci-cd.yml`](.github/workflows/ci-cd.yml)) |
| Alojamiento | Railway (plan gratuito, sin tarjeta; servicio con Docker) |
| Artefacto | Imagen `ghcr.io/obedguzmanguz/orbita-kids-api:<versión>` |
| Monitoreo | `/metrics` (Prometheus) · tablero de Grafana · sonda programada |
| URL pública | https://orbita-kids-api-production.up.railway.app ([`/docs`](https://orbita-kids-api-production.up.railway.app/docs)) |

## Endpoints

| Método | Ruta | Uso |
|---|---|---|
| GET | `/health` | Salud básica. Railway la usa para aprobar cada despliegue. |
| GET | `/ready` | Lista para tráfico (datos cargados, `API_KEY` configurada). |
| GET | `/version` | Versión, commit y tiempo en línea. El pipeline la usa para verificar. |
| GET | `/metrics` | Métricas en formato Prometheus. |
| GET | `/docs` | Documentación interactiva (Swagger). |
| GET | `/api/v1/misiones` | Catálogo de misiones (`?grado=1`). |
| GET | `/api/v1/misiones/{id}` | Detalle de una misión. |
| POST | `/api/v1/misiones/{id}/intentos` | Registra un intento. Requiere `X-API-Key`. Idempotente por `intento_id`. |
| GET | `/api/v1/estudiantes/{id}/progreso` | Progreso del estudiante (`luna.astro`, `teo.cosmos`). |

Detalle del contrato: [`docs/API.md`](docs/API.md).

## Estructura

```
app/                 código de la API (config, datos, observabilidad)
tests/               pruebas unitarias y de contrato (pytest)
scripts/             build, pruebas, despliegue, verificación, reversión, sonda
.github/workflows/   ci-cd.yml · rollback.yml · monitoreo.yml
Dockerfile           imagen de ejecución (multi-etapa, usuario sin privilegios)
monitoreo/           Prometheus + Grafana para la API publicada
docs/                contrato de la API y procedimiento de recuperación
```

## Variables de entorno

| Variable | Valor por defecto | Descripción |
|---|---|---|
| `APP_ENV` | `local` (`production` en la imagen) | Nombre del entorno. |
| `LOG_LEVEL` | `INFO` | Nivel de los registros (JSON a la salida estándar). |
| `API_KEY` | — | Clave para registrar intentos. Se define en Railway → *Variables*; nunca va en el repo. |
| `CORS_ORIGINS` | `*` | Orígenes permitidos, separados por coma. |
| `METRICS_TOKEN` | — | Si existe, `/metrics` exige `Authorization: Bearer <token>` (o Basic auth). |
| `PORT` | `8000` | Puerto HTTP (Railway asigna el suyo). |
| `GIT_COMMIT` / archivo `COMMIT` | — | Commit que reporta `/version` (el pipeline escribe `COMMIT` antes de desplegar). |

Copia [`.env.example`](.env.example) a `.env` para correr en local.

## Correr en local

Requisitos: Docker y, para los scripts, Git Bash (en Windows) y Python 3.12.

```bash
cp .env.example .env
./scripts/build.sh          # genera la imagen orbita-kids-api:<versión>
./scripts/run_local.sh      # http://localhost:8000/docs
python scripts/smoke_test.py http://localhost:8000 --api-key cambia-esta-clave
```

Sin Docker:

```bash
pip install -r requirements-dev.txt
./scripts/test.sh                       # lint + pruebas + cobertura
uvicorn app.main:app --reload
```

## Pipeline

```
push / PR a main ──► 1 Lint y pruebas ──► 2 Imagen Docker + pruebas de humo del contenedor ──► GHCR
tag vX.Y.Z ────────► 1 ──► 2 ──► 3 Despliegue en Railway (railway up) + verificación pública ──► 4 Release
```

1. **Lint y pruebas** — `ruff` y `pytest` con cobertura; revisa que el tag coincida con `VERSION`.
2. **Artefacto** — construye la imagen, la levanta, corre las pruebas de humo, espera el
   `HEALTHCHECK` de Docker y la publica en GitHub Container Registry.
3. **Despliegue** — sube el código del commit a Railway con `railway up` y espera a que `/version`
   reporte ese commit; luego corre las pruebas de humo contra la URL pública.
4. **Liberación** — crea el GitHub Release con las notas y las evidencias.

### Liberar una versión nueva

```bash
./scripts/release.sh 1.1.0 "Qué cambió"
git push origin main --follow-tags
```

O desde GitHub, sin terminal: actualiza `VERSION` y `CHANGELOG.md` en `main` y ejecuta
*Actions* → *CI/CD · liberación y despliegue* → *Run workflow* con **liberar** marcado. Al pasar la
verificación, el pipeline crea el tag `v<VERSION>` y el Release.

## Configuración inicial (una sola vez)

1. **Railway** (https://railway.com) → entrar con GitHub. No pide tarjeta.
2. *New Project* → *Empty Project*. Dentro: *Create* → *Empty Service* y nómbralo `orbita-kids-api`.
3. En el servicio:
   - *Variables* → `API_KEY` = `${{secret(32)}}` (Railway genera un valor aleatorio).
   - *Variables* → `PORT` = `8000`.
   - *Settings* → *Deploy* → *Healthcheck Path* = `/health`.
   - *Settings* → *Networking* → *Generate Domain* (puerto `8000`) → copiar la URL pública.
4. En el proyecto: *Settings* → *Tokens* → crear un token de proyecto para el entorno `production`.
5. En GitHub → *Settings* → *Secrets and variables* → *Actions*:
   - **Secret** `RAILWAY_TOKEN` = el token de proyecto.
   - **Variable** `API_URL` = la URL pública, por ejemplo `https://orbita-kids-api-production.up.railway.app`.
6. Subir un tag `vX.Y.Z` (ver arriba) o ejecutar *Actions* → *CI/CD* → *Run workflow*.

## Monitoreo

- **Registros:** Railway → servicio → *Deployments* → *View logs* (una línea JSON por petición,
  con `request_id`, `status` y `duration_ms`).
- **Tablero en vivo (Grafana Cloud):** _enlace público pendiente_ · cómo se conectó:
  [`monitoreo/GRAFANA_CLOUD.md`](monitoreo/GRAFANA_CLOUD.md).
- **Métricas:** `GET /metrics` (protegido con `METRICS_TOKEN`). Versión local con Docker:
  [`monitoreo/README.md`](monitoreo/README.md).
- **Sonda programada:** el workflow *Monitoreo* mide disponibilidad y latencia cada 30 minutos.
- **Tráfico de demostración:** el workflow *Tráfico de demostración* genera peticiones para que
  el tablero tenga datos antes de una presentación.

## Recuperación ante fallos

Ver [`docs/RECUPERACION.md`](docs/RECUPERACION.md). Resumen: si un despliegue nuevo no pasa `/health`,
Railway conserva la versión anterior; para volver a una versión estable se ejecuta *Actions* →
*Reversión (rollback)* con el tag, o `./scripts/rollback.sh v1.0.0`.
