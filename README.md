<div align="center">

# 🚀 Órbita Kids · API

**API del backend de Órbita Kids, liberada y desplegada con un pipeline de DevOps:**
pruebas automatizadas → imagen Docker → despliegue en Railway → verificación → monitoreo en Grafana Cloud.

[![CI/CD](https://github.com/ObedGuzmanGuz/orbita-kids-api/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/ObedGuzmanGuz/orbita-kids-api/actions/workflows/ci-cd.yml)
[![Versión](https://img.shields.io/github/v/release/ObedGuzmanGuz/orbita-kids-api?label=versi%C3%B3n&color=5B5BD6)](https://github.com/ObedGuzmanGuz/orbita-kids-api/releases)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-imagen-2496ED?logo=docker&logoColor=white)](https://github.com/ObedGuzmanGuz/orbita-kids-api/pkgs/container/orbita-kids-api)
[![Railway](https://img.shields.io/badge/Railway-producci%C3%B3n-0B0D0E?logo=railway&logoColor=white)](https://orbita-kids-api-production.up.railway.app/docs)
[![Grafana](https://img.shields.io/badge/Grafana-monitoreo%20en%20vivo-F46800?logo=grafana&logoColor=white)](https://mintspring307.grafana.net/public-dashboards/5379bb41712b469b97754a0cf3ee4151)

[**📘 API en vivo**](https://orbita-kids-api-production.up.railway.app/docs) ·
[**📊 Monitoreo en vivo**](https://mintspring307.grafana.net/public-dashboards/5379bb41712b469b97754a0cf3ee4151) ·
[**🚢 Versiones**](https://github.com/ObedGuzmanGuz/orbita-kids-api/releases) ·
[**⚙️ Pipeline**](https://github.com/ObedGuzmanGuz/orbita-kids-api/actions)

</div>

---

## 📌 Acerca del proyecto

**Órbita Kids** es una app móvil educativa para niños de primaria: misiones de matemáticas y
lectura acompañadas por un astronauta. Este repositorio contiene su **API del backend**,
hosteada en **Railway**, que la app usa para:

- 🪐 **Consultar el catálogo de misiones** por grado y el detalle de cada una.
- ⭐ **Registrar los intentos** de cada estudiante y calcular sus estrellas.
- 📈 **Consultar el progreso** del estudiante: misiones completadas y estrellas acumuladas.

La API es la **unidad desplegable** del trabajo final de *Gestión del Proceso de Desarrollo de
Software* (opción B: API del backend). Con ella se implementa el proceso completo de DevOps:
generar una versión identificable, probarla, empaquetarla, desplegarla, verificarla en
producción, monitorearla y revertirla si algo falla.

## 🔗 Enlaces rápidos

| Recurso | Enlace |
|---|---|
| API en producción | https://orbita-kids-api-production.up.railway.app |
| Documentación interactiva (Swagger) | [/docs](https://orbita-kids-api-production.up.railway.app/docs) |
| Salud y versión desplegada | [/health](https://orbita-kids-api-production.up.railway.app/health) · [/version](https://orbita-kids-api-production.up.railway.app/version) |
| Tablero de monitoreo (público, solo lectura) | [Grafana Cloud · Órbita Kids · API](https://mintspring307.grafana.net/public-dashboards/5379bb41712b469b97754a0cf3ee4151) |
| Ejecuciones del pipeline | [GitHub Actions](https://github.com/ObedGuzmanGuz/orbita-kids-api/actions) |
| Versiones liberadas y evidencias | [Releases](https://github.com/ObedGuzmanGuz/orbita-kids-api/releases) |
| Imagen Docker (artefacto) | `ghcr.io/obedguzmanguz/orbita-kids-api:<versión>` |

## 🏗️ Arquitectura

```mermaid
flowchart LR
    DEV["👩‍💻 Equipo<br/>cambio de código"] -->|push / tag| GH["GitHub<br/>repositorio"]
    GH --> GA["GitHub Actions<br/>pipeline CI/CD"]
    GA -->|imagen versionada| GHCR["GHCR<br/>registro de imágenes"]
    GA -->|railway up| RW["Railway<br/>API en producción"]
    APP["📱 App Órbita Kids"] -->|HTTPS /api/v1| RW
    GC["Grafana Cloud<br/>Metrics Endpoint"] -->|lee /metrics cada minuto<br/>con token| RW
    GC --> DASH["📊 Tablero público"]
    GA -->|sonda cada 30 min| RW
```

## ⚙️ Pipeline de liberación y despliegue

Definido en [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml). Cada etapa llama a un
script de [`scripts/`](scripts), así que también se puede ejecutar a mano.

```mermaid
flowchart TD
    A["Cambio de código y versión<br/>push a main · tag vX.Y.Z · Run workflow"] --> B["1 · Lint y pruebas<br/>ruff + pytest + cobertura"]
    B --> C["2 · Artefacto<br/>imagen Docker + pruebas de humo + HEALTHCHECK<br/>publicación en GHCR"]
    C --> D{"¿Liberación?"}
    D -- "no (push a main)" --> E["Fin: imagen lista en GHCR"]
    D -- "sí (tag o Run workflow)" --> F["3 · Despliegue en Railway<br/>railway up con el commit exacto"]
    F --> G["4 · Verificación posterior<br/>/version = commit · pruebas de humo públicas"]
    G -- "falla" --> R["Reversión<br/>workflow rollback a la versión estable"]
    G -- "pasa" --> H["5 · GitHub Release<br/>tag + notas + zip de evidencias"]
```

| Etapa | Qué hace | Script |
|---|---|---|
| 1 · Lint y pruebas | Estilo con `ruff`, 32 pruebas unitarias y de contrato con `pytest`, cobertura y validación de que el tag coincide con `VERSION` | [`test.sh`](scripts/test.sh) |
| 2 · Artefacto | Construye la imagen, la levanta, corre las pruebas de humo, espera el `HEALTHCHECK` y la publica en GHCR | [`build.sh`](scripts/build.sh) · [`smoke_test.py`](scripts/smoke_test.py) |
| 3 · Despliegue | Sube el código del commit a Railway; Railway solo activa la versión si `/health` responde | [`deploy.sh`](scripts/deploy.sh) |
| 4 · Verificación | Espera a que `/version` muestre el commit nuevo y corre las pruebas de humo en la URL pública | [`verify_deploy.py`](scripts/verify_deploy.py) |
| 5 · Liberación | Crea el tag y el GitHub Release con las notas del `CHANGELOG.md` y las evidencias | `gh release create` |

**Otros workflows**

| Workflow | Para qué sirve |
|---|---|
| [`rollback.yml`](.github/workflows/rollback.yml) | Reversión: vuelve a desplegar una versión estable anterior y la verifica |
| [`monitoreo.yml`](.github/workflows/monitoreo.yml) | Sonda cada 30 minutos: disponibilidad y latencia desde fuera; avisa por correo si falla |
| [`trafico-demo.yml`](.github/workflows/trafico-demo.yml) | Genera tráfico de prueba para que el tablero muestre actividad antes de presentar |

## 📊 Monitoreo e indicadores

El [**tablero público de Grafana Cloud**](https://mintspring307.grafana.net/public-dashboards/5379bb41712b469b97754a0cf3ee4151)
lee `GET /metrics` de la API cada minuto. Configuración paso a paso en
[`monitoreo/GRAFANA_CLOUD.md`](monitoreo/GRAFANA_CLOUD.md).

| Indicador | Objetivo (SLO) | Medido (8 dic 2026) |
|---|---|---|
| Disponibilidad | ≥ 99 % | ✅ 100 % |
| Latencia p95 | ≤ 500 ms | ✅ 185 ms |
| Errores del servidor (5xx) | < 1 % de las respuestas | ✅ 0 % |

**Fuentes de información**

- **Registros:** una línea JSON por petición (`request_id`, ruta, código, `duration_ms`), en Railway → *Deployments* → *View logs*.
- **Métricas:** `GET /metrics` en formato Prometheus, protegido con `METRICS_TOKEN`.
- **Tablero:** estado, medidores de los tres indicadores, versión y commit en producción, tráfico por ruta y por código HTTP, latencias, intentos por misión, memoria y reinicios.
- **Sonda:** el workflow *Monitoreo* mide desde fuera cada 30 minutos.

## 🔌 Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Salud básica; Railway la usa para aprobar cada despliegue |
| `GET` | `/ready` | Lista para recibir tráfico (datos cargados, clave configurada) |
| `GET` | `/version` | Versión, commit y tiempo en línea |
| `GET` | `/metrics` | Métricas Prometheus (requiere token si existe `METRICS_TOKEN`) |
| `GET` | `/api/v1/misiones` | Catálogo de misiones (`?grado=1`) |
| `GET` | `/api/v1/misiones/{id}` | Detalle de una misión |
| `POST` | `/api/v1/misiones/{id}/intentos` | Registra un intento (`X-API-Key`; idempotente por `intento_id`) |
| `GET` | `/api/v1/estudiantes/{id}/progreso` | Progreso del estudiante (`luna.astro`, `teo.cosmos`) |

<details>
<summary><b>Ejemplo: registrar un intento</b></summary>

```bash
curl -X POST https://orbita-kids-api-production.up.railway.app/api/v1/misiones/m-01/intentos \
  -H "Content-Type: application/json" \
  -H "X-API-Key: <clave>" \
  -d '{"estudiante_id": "luna.astro", "aciertos": 4, "total": 5}'
```

```json
{"intento_id": "…", "mision_id": "m-01", "estudiante_id": "luna.astro",
 "aciertos": 4, "total": 5, "porcentaje": 80, "estrellas": 2, "registrado_en": "…"}
```

Contrato completo: [`docs/API.md`](docs/API.md).
</details>

## 🗂️ Estructura del repositorio

```
orbita-kids-api/
├── app/                    código de la API (configuración, datos, logs y métricas)
├── tests/                  pruebas unitarias y de contrato (pytest)
├── scripts/                construcción, pruebas, despliegue, verificación, reversión, sonda
├── .github/workflows/      ci-cd · rollback · monitoreo · trafico-demo
├── monitoreo/              tablero de Grafana (Cloud y local) y guía de configuración
├── docs/                   contrato de la API y procedimiento de recuperación
├── Dockerfile              imagen multietapa con usuario sin privilegios y HEALTHCHECK
├── VERSION                 versión actual (se publica como tag vX.Y.Z)
└── CHANGELOG.md            cambios de cada versión
```

## 🔐 Configuración

**Variables de entorno de la API** (en Railway → *Variables*; en local, `.env` a partir de [`.env.example`](.env.example)):

| Variable | Uso |
|---|---|
| `API_KEY` | Clave que exige el registro de intentos. En Railway: `${{secret(32)}}` |
| `METRICS_TOKEN` | Token que exige `/metrics` (Bearer o Basic auth) |
| `PORT` | Puerto de Uvicorn (`8000`) |
| `LOG_LEVEL` · `CORS_ORIGINS` | Nivel de registros (`INFO`) y orígenes permitidos (`*`) |

**Secretos y variables del pipeline** (GitHub → *Settings* → *Secrets and variables* → *Actions*):

| Nombre | Tipo | Uso |
|---|---|---|
| `RAILWAY_TOKEN` | Secreto | Token de proyecto de Railway para desplegar |
| `METRICS_TOKEN` | Secreto (opcional) | Permite verificar `/metrics` después de desplegar |
| `API_KEY` | Secreto (opcional) | Permite que el tráfico de prueba registre intentos |
| `API_URL` | Variable | URL pública del servicio |

> [!IMPORTANT]
> Ninguna contraseña ni token está en el repositorio. `.env` y los archivos de tokens están en `.gitignore`.

## 💻 Correr en local

Requisitos: Docker, Python 3.12 y Git Bash (en Windows).

```bash
cp .env.example .env
./scripts/build.sh          # genera la imagen orbita-kids-api:<versión>
./scripts/run_local.sh      # http://localhost:8000/docs
python scripts/smoke_test.py http://localhost:8000 --api-key cambia-esta-clave
```

Sin Docker:

```bash
pip install -r requirements-dev.txt
./scripts/test.sh                 # lint + pruebas + cobertura
uvicorn app.main:app --reload
```

## 🚢 Liberar una versión nueva

**Desde la terminal:**

```bash
./scripts/release.sh 1.2.0 "Qué cambió"
git push origin main --follow-tags
```

**Desde GitHub:** actualiza `VERSION` y `CHANGELOG.md` en `main` y ejecuta
*Actions* → *CI/CD · liberación y despliegue* → *Run workflow* con **liberar** marcado.

En ambos casos el pipeline prueba, construye, despliega, verifica y publica el Release.

## 🛟 Recuperación ante fallos

| Situación | Qué pasa | Qué hacer |
|---|---|---|
| Falla una prueba o la imagen | Nada se despliega | Revisar el job, corregir y volver a subir |
| La versión nueva no pasa `/health` | Railway mantiene la versión anterior | Revisar los registros del despliegue |
| La verificación pública falla | La versión está en línea pero responde mal | **Reversión inmediata** |

**Reversión:** *Actions* → *Reversión (rollback)* → *Run workflow* → `v1.0.0`
(o `./scripts/rollback.sh v1.0.0`). Procedimiento completo, incluido cómo recrear el servicio
desde cero: [`docs/RECUPERACION.md`](docs/RECUPERACION.md).

## 🧰 Tecnologías

| Área | Herramientas |
|---|---|
| API | Python 3.12 · FastAPI · Uvicorn · Pydantic |
| Calidad y pruebas | pytest · pytest-cov · ruff |
| Artefacto | Docker · GitHub Container Registry |
| CI/CD | GitHub Actions · Railway CLI |
| Alojamiento | Railway |
| Observabilidad | Prometheus client · Grafana Cloud (Metrics Endpoint) · registros JSON |

---

<div align="center">

Trabajo final · *Gestión del Proceso de Desarrollo de Software* · Equipo **Órbita Kids** · 2026

</div>
