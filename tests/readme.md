# 🧪 Pruebas automatizadas

Pruebas unitarias y de contrato de la API de **Órbita Kids**, escritas con **pytest**. Corren en
la **etapa 1** del pipeline ([`ci-cd.yml`](../.github/workflows/ci-cd.yml)) en cada push, pull
request y liberación. Si una sola falla, el pipeline se detiene y la versión no se despliega.

| Resumen | |
|---|---|
| Casos de prueba | **32** en 3 archivos |
| Cobertura del código de `app/` | **93.2 %** (versión 1.1.0) |
| Tiempo de ejecución | menos de 1 segundo |
| Herramientas | pytest · pytest-cov · TestClient de FastAPI · ruff |

## 🗺️ Dónde entran en el proceso

```mermaid
flowchart LR
    C["Cambio de código"] --> L["ruff<br/>estilo y errores comunes"]
    L --> P["pytest<br/>32 pruebas + cobertura"]
    P -- "pasan" --> A["Etapa 2: imagen Docker<br/>+ pruebas de humo"]
    P -- "falla alguna" --> X["Pipeline detenido<br/>producción no cambia"]
```

Las **pruebas de esta carpeta** revisan el código por dentro, sin levantar un servidor. Las
**pruebas de humo** ([`scripts/smoke_test.py`](../scripts/smoke_test.py)) revisan desde fuera el
contenedor y la URL pública ya desplegada.

## ▶️ Cómo correrlas

Desde la raíz del repositorio:

```bash
pip install -r requirements-dev.txt
./scripts/test.sh          # lint + pruebas + cobertura (igual que el pipeline)
```

O solo las pruebas:

```bash
pytest                                   # todas
pytest tests/test_api.py                 # un archivo
pytest -k intento                        # las que tengan "intento" en el nombre
pytest --cov=app --cov-report=term-missing   # con cobertura línea por línea
```

`test.sh` deja los reportes en `reportes/pruebas.xml` (JUnit) y `reportes/cobertura.xml`; el
pipeline los publica como tabla en el resumen de la ejecución y los adjunta a cada Release.

## 📁 Archivos

| Archivo | Qué prueba | Casos |
|---|---|---|
| [`conftest.py`](conftest.py) | Configuración común (no contiene pruebas) | — |
| [`test_operacion.py`](test_operacion.py) | Rutas que usan el despliegue y el monitoreo | 6 |
| [`test_api.py`](test_api.py) | Contrato de la app móvil (`/api/v1`) y reglas de negocio | 18 |
| [`test_metricas_protegidas.py`](test_metricas_protegidas.py) | Protección de `/metrics` con `METRICS_TOKEN` | 8 |

### ⚙️ `conftest.py`

- Fija el entorno de prueba **antes** de importar la API: `API_KEY=clave-de-prueba`,
  `APP_ENV=test` y `LOG_LEVEL=WARNING`.
- **`cliente`**: un `TestClient` de FastAPI que ejecuta el arranque de la app y **vacía los
  intentos guardados** antes de cada prueba, para que ninguna dependa de otra.
- **`cabeceras`**: la cabecera `X-API-Key` válida para las peticiones de escritura.

### 🩺 `test_operacion.py` · rutas operativas

| Prueba | Comprueba que… |
|---|---|
| `test_health_responde_ok` | `/health` responde 200 con `{"status": "ok"}` (lo usa Railway para aprobar cada despliegue) |
| `test_ready_con_configuracion_completa` | `/ready` responde `ready` cuando los datos y la clave están cargados |
| `test_version_coincide_con_archivo_version` | `/version` reporta la misma versión que el archivo `VERSION`, el entorno y el commit |
| `test_metrics_expone_formato_prometheus` | `/metrics` expone peticiones, latencias y la versión desplegada |
| `test_cada_respuesta_lleva_request_id` | Cada respuesta devuelve el `X-Request-ID` para rastrear la petición en los registros |
| `test_ruta_inexistente_da_404` | Una ruta que no existe responde 404 |

### 🪐 `test_api.py` · contrato de la app móvil

| Prueba | Comprueba que… |
|---|---|
| `test_listar_misiones` | El catálogo trae misiones con todos los campos que usa la app |
| `test_filtrar_misiones_por_grado` | `?grado=2` devuelve solo misiones de ese grado |
| `test_obtener_mision_y_404` | Se obtiene una misión por id y una que no existe da 404 |
| `test_registrar_intento_requiere_api_key` | Registrar un intento sin clave o con una clave incorrecta da 401 |
| `test_registrar_intento_y_progreso` | Un intento válido da 201 con porcentaje y estrellas, y se refleja en el progreso |
| `test_reenviar_mismo_intento_no_lo_duplica` | Reenviar el mismo `intento_id` (sincronización del teléfono) no lo cuenta dos veces |
| `test_intento_invalido_da_422` · 4 casos | Rechaza aciertos mayores que el total, aciertos negativos, total 0 y falta de estudiante |
| `test_intento_con_estudiante_o_mision_inexistente` | Estudiante o misión inexistentes dan 404 |
| `test_progreso_estudiante_inexistente` | El progreso de un estudiante que no existe da 404 |
| `test_calcular_estrellas` · 6 casos | Regla de estrellas: 3 con 90 % o más, 2 con 70 %, 1 con 40 %, 0 debajo |

### 🔐 `test_metricas_protegidas.py` · seguridad de `/metrics`

Grafana Cloud solo lee métricas de URLs protegidas, así que `/metrics` exige un token cuando
existe `METRICS_TOKEN`.

| Prueba | Comprueba que… |
|---|---|
| `test_sin_token_configurado_metrics_es_abierto` | Sin `METRICS_TOKEN` (en local), `/metrics` responde sin credenciales |
| `test_con_token_configurado_rechaza_sin_credenciales` | Con token configurado, sin credenciales da 401 e indica el esquema `Bearer` |
| `test_con_token_acepta_bearer` | Acepta `Authorization: Bearer <token>` |
| `test_con_token_acepta_basic_auth` | Acepta Basic auth con el token como contraseña |
| `test_con_token_rechaza_credenciales_incorrectas` · 3 casos | Rechaza un token equivocado, un Basic mal formado y un esquema desconocido |
| `test_health_no_requiere_token` | `/health` sigue abierto aunque `/metrics` esté protegido |

## ✍️ Cómo agregar una prueba

1. Crea una función `test_…` en el archivo que corresponda (o un archivo nuevo `test_….py`).
2. Pide el fixture `cliente` y, si escribes datos, también `cabeceras`.
3. Usa `@pytest.mark.parametrize` cuando sea la misma regla con varios valores.
4. Corre `./scripts/test.sh` antes de subir el cambio: el estilo (`ruff`) también se revisa.

```python
def test_mision_tiene_planeta(cliente):
    r = cliente.get("/api/v1/misiones/m-01")
    assert r.status_code == 200
    assert r.json()["planeta"] == "Luna"
```
