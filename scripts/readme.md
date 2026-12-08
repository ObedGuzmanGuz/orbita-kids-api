# 🛠️ Scripts

Scripts que automatizan la construcción, las pruebas, el despliegue y el monitoreo de la API de
**Órbita Kids**. El pipeline de GitHub Actions ([`ci-cd.yml`](../.github/workflows/ci-cd.yml))
llama a estos mismos scripts, así que cualquier paso se puede repetir a mano, igual que en el
pipeline.

| Grupo | Scripts |
|---|---|
| 🔁 [Flujo de trabajo (pipeline)](#-flujo-de-trabajo-pipeline) | `test.sh` · `build.sh` · `release.sh` · `resumen_pruebas.py` |
| 🧱 [Generación del entorno de liberación](#-generación-del-entorno-de-liberación) | `run_local.sh` |
| 🧪 [Pruebas en el entorno de liberación](#-pruebas-en-el-entorno-de-liberación) | `smoke_test.py` · `verify_deploy.py` · `sonda.py` · `trafico_demo.py` |
| 🚀 [Despliegue y reversión](#-despliegue-y-reversión) | `deploy.sh` · `rollback.sh` |

## 🗺️ Dónde entra cada script

```mermaid
flowchart LR
    R["release.sh<br/>versión + tag"] --> T["test.sh<br/>lint + pruebas"]
    T --> B["build.sh<br/>imagen Docker"]
    B --> S["smoke_test.py<br/>contenedor"]
    S --> D["deploy.sh<br/>Railway"]
    D --> V["verify_deploy.py<br/>URL pública"]
    V -- falla --> RB["rollback.sh<br/>versión anterior"]
    V -- pasa --> M["sonda.py<br/>monitoreo continuo"]
```

## 📋 Requisitos

- **Git Bash** (en Windows) o cualquier terminal Bash para los `.sh`.
- **Python 3.12** para los `.py`. Solo usan la biblioteca estándar, salvo `test.sh`, que necesita
  `pip install -r requirements-dev.txt`.
- **Docker** para `build.sh` y `run_local.sh`.
- Ejecutarlos desde la **raíz del repositorio**, por ejemplo `./scripts/test.sh`.

---

## 🔁 Flujo de trabajo (pipeline)

### `test.sh` · lint y pruebas automatizadas

Revisa el estilo con `ruff` y corre las pruebas unitarias y de contrato con `pytest`, con reporte
de cobertura. Es la **etapa 1** del pipeline.

```bash
./scripts/test.sh
```

Genera `reportes/pruebas.xml` (JUnit) y `reportes/cobertura.xml`.

### `build.sh` · generación del artefacto

Construye la imagen Docker y la etiqueta con la versión de `VERSION`, con el commit y con
`latest`. Es la **etapa 2** del pipeline.

```bash
./scripts/build.sh
# Con el nombre del registro:
IMAGE=ghcr.io/obedguzmanguz/orbita-kids-api ./scripts/build.sh
```

| Variable | Uso |
|---|---|
| `IMAGE` | Nombre de la imagen (por defecto `orbita-kids-api`) |
| `GIT_COMMIT` | Commit que se graba en la imagen (por defecto, el `HEAD` actual) |

### `release.sh` · preparar una versión nueva

Actualiza `VERSION` y `CHANGELOG.md`, crea el commit y el tag anotado `vX.Y.Z`. Al subir el tag,
el pipeline completo prueba, construye, despliega, verifica y publica el Release.

```bash
./scripts/release.sh 1.2.0 "Qué cambió en esta versión"
git push origin main --follow-tags
```

Se detiene si hay cambios sin guardar, si el formato no es `X.Y.Z` o si el tag ya existe.

### `resumen_pruebas.py` · evidencia de las pruebas

Convierte los reportes de `pytest` en una tabla (total, correctas, fallidas y cobertura) que se
muestra en el resumen de la ejecución de GitHub Actions.

```bash
python scripts/resumen_pruebas.py reportes/pruebas.xml reportes/cobertura.xml
```

---

## 🧱 Generación del entorno de liberación

### `run_local.sh` · levantar el mismo contenedor que en producción

Arranca la imagen construida con las variables de `.env` y espera a que `/health` responda.

```bash
cp .env.example .env       # una sola vez; ajusta API_KEY
./scripts/build.sh
./scripts/run_local.sh     # http://localhost:8000/docs
```

| Variable | Uso |
|---|---|
| `IMAGE` | Imagen a levantar (por defecto `orbita-kids-api:latest`) |

El entorno de producción está descrito en el [`Dockerfile`](../Dockerfile) y en
[`docs/RECUPERACION.md`](../docs/RECUPERACION.md) (cómo recrear el servicio en Railway).

---

## 🧪 Pruebas en el entorno de liberación

### `smoke_test.py` · pruebas de humo

Comprueba que una instancia en ejecución responde bien. Se usa contra el contenedor recién
construido (etapa 2) y contra la URL pública (etapa 4).

| Prueba | Resultado esperado |
|---|---|
| `GET /health` | 200 `{"status": "ok"}` |
| `GET /ready` | 200, datos cargados y clave configurada |
| `GET /version` | La versión, y el commit esperado si se indica `--commit` |
| `GET /api/v1/misiones` | 200 con al menos una misión |
| `GET /metrics` | 200 con el token, o 401 si está protegido y no se manda |
| `POST` intento sin clave | 401 |
| `POST` intento con clave | 201 y 2 estrellas (solo con `--api-key`) |

```bash
python scripts/smoke_test.py https://orbita-kids-api-production.up.railway.app
python scripts/smoke_test.py http://localhost:8000 --api-key <clave> --salida reportes/smoke.json
```

| Opción | Uso |
|---|---|
| `--api-key` | Clave para probar el registro de intentos (o variable `API_KEY`) |
| `--metrics-token` | Token de `/metrics` (o variable `METRICS_TOKEN`) |
| `--commit` | Commit que debe reportar `/version` |
| `--salida` | Archivo JSON donde guardar los resultados |

Termina con código 1 si alguna prueba falla, lo que detiene el pipeline.

### `verify_deploy.py` · verificación posterior al despliegue

Espera a que la URL pública reporte en `/version` el commit recién desplegado y luego corre las
pruebas de humo. Es la **etapa 4** del pipeline.

```bash
python scripts/verify_deploy.py https://orbita-kids-api-production.up.railway.app --commit <sha>
```

| Opción | Uso |
|---|---|
| `--commit` | SHA que debe quedar publicado (obligatorio) |
| `--timeout` | Segundos máximos de espera (por defecto 900) |
| `--intervalo` | Segundos entre intentos (por defecto 20) |
| `--salida` | Reporte JSON (por defecto `reportes/verificacion.json`) |

Usa `METRICS_TOKEN` del entorno si existe.

### `sonda.py` · indicadores de operación

Mide desde fuera la **disponibilidad** y la **latencia** (p50, p95 y máxima) y avisa si la
primera petición tardó más de 5 s. Agrega una fila a `reportes/sonda.csv` y sale con código 1 si
no se cumple el objetivo de disponibilidad. El workflow *Monitoreo* la corre cada 30 minutos.

```bash
python scripts/sonda.py https://orbita-kids-api-production.up.railway.app --muestras 20
```

| Opción | Uso |
|---|---|
| `--muestras` | Número de peticiones (por defecto 10) |
| `--slo-disponibilidad` | Objetivo en % (por defecto 99) |
| `--slo-p95-ms` | Objetivo de latencia p95 en ms (por defecto 500) |
| `--csv` | Archivo donde acumular las mediciones |

### `trafico_demo.py` · tráfico de prueba

Simula estudiantes que consultan misiones y progreso y registran intentos, con algunos 401 y 404
a propósito, para que el tablero de Grafana muestre actividad. Nunca provoca errores 5xx. El
workflow *Tráfico de demostración* lo ejecuta desde GitHub.

```bash
python scripts/trafico_demo.py https://orbita-kids-api-production.up.railway.app --minutos 10
API_KEY=<clave> python scripts/trafico_demo.py <url>   # también registra intentos
```

---

## 🚀 Despliegue y reversión

### `deploy.sh` · desplegar en Railway

Sube el código del commit a Railway con la CLI de Railway y espera a que termine el build. Antes
escribe el commit en el archivo `COMMIT`, para que `/version` lo reporte y la verificación lo
compare. Es la **etapa 3** del pipeline.

```bash
RAILWAY_TOKEN=<token> ./scripts/deploy.sh            # commit actual
RAILWAY_TOKEN=<token> ./scripts/deploy.sh <sha>
```

| Variable | Uso |
|---|---|
| `RAILWAY_TOKEN` | Token de proyecto de Railway (obligatorio, nunca se imprime) |
| `RAILWAY_SERVICE` | Servicio a desplegar (por defecto `orbita-kids-api`) |

Si la CLI de Railway no está instalada, la instala con `npm`.

### `rollback.sh` · reversión a una versión estable

Vuelve a desplegar el código exacto de un tag anterior y verifica que quedó en línea. Es lo que
ejecuta el workflow *Reversión (rollback)*.

```bash
export RAILWAY_TOKEN=<token>
export API_URL=https://orbita-kids-api-production.up.railway.app
./scripts/rollback.sh v1.0.0
```

---

## 🔐 Secretos

Ningún script guarda ni imprime claves: todas se leen de variables de entorno. En el pipeline
vienen de *Settings → Secrets and variables → Actions* (`RAILWAY_TOKEN`, `METRICS_TOKEN`,
`API_KEY`) y la URL de la variable `API_URL`. En local, no escribas tokens en archivos del
repositorio.
