# Monitoreo publicado en Grafana Cloud

Grafana Cloud (plan gratuito, sin tarjeta) lee `GET /metrics` de la API desplegada en Railway
cada minuto con su integración **Metrics Endpoint**. El tablero «Órbita Kids · API» se comparte
con un enlace público de solo lectura, que está en el README del repositorio.

```
API en Railway ──/metrics (token)──► Grafana Cloud: Metrics Endpoint ──► Prometheus ──► tablero ──► enlace público
```

## Configuración (una sola vez)

### 1. Proteger /metrics en Railway

Grafana Cloud solo acepta URLs protegidas con credenciales.

1. Railway → servicio `orbita-kids-api` → *Variables* → nueva variable
   `METRICS_TOKEN` = `${{secret(32)}}` → *Deploy*.
2. Copia el valor generado (ícono del ojo). Lo usarás en el paso 2.
3. Opcional: guarda el mismo valor en GitHub como secreto `METRICS_TOKEN`; así la verificación
   del pipeline también revisa `/metrics` con el token.

Sin el token, `/metrics` responde **401**.

### 2. Conectar Grafana Cloud a la API

1. Crea una cuenta en https://grafana.com (plan *Free*) y un *stack*.
2. En tu stack de Grafana: *Connections* → *Add new connection* → **Metrics Endpoint**.
3. Crea un *scrape job*:
   - **Scrape job name:** `orbita-kids-api`
   - **Scrape job URL:** `https://orbita-kids-api-production.up.railway.app/metrics`
   - **Scrape interval:** 1 minuto
   - **Authentication:** *Bearer* con el valor de `METRICS_TOKEN`
     (o *Basic*: usuario `grafana`, contraseña = el token)
4. *Test connection* → *Save scrape job* → *Install*.

### 3. Importar el tablero

1. *Dashboards* → *New* → *Import* → sube `monitoreo/grafana-cloud/orbita-kids-api.json`.
2. En **Prometheus**, elige la fuente de tu stack (`grafanacloud-<stack>-prom`) → *Import*.

Para actualizarlo después de regenerarlo (`python monitoreo/generar_dashboard.py`), impórtalo
otra vez: como tiene un uid fijo (`orbita-kids-api-cloud`), Grafana ofrece **Overwrite** y el
enlace público se conserva.

### Datos para la demostración

Si la API casi no recibe tráfico, las gráficas se ven vacías. *Actions* → **Tráfico de
demostración** → *Run workflow* genera peticiones durante los minutos que indiques (incluye
algunos 401 y 404 a propósito). Con el secreto `API_KEY` en GitHub (el mismo valor que en
Railway) también registra intentos de misión.

### 4. Compartirlo con un enlace público

1. Abre el tablero → *Share* → **Share externally**.
2. *Link access*: **Anyone with the link** → acepta el aviso → *Accept*.
3. *Copy external link*. Ese enlace va en el README (sección *Monitoreo*).

El enlace es de solo lectura y no deja hacer consultas libres a los datos; se puede pausar o
revocar desde *Dashboards* → *Shared dashboards*.

## Qué mide

| Panel | Indicador y objetivo |
|---|---|
| Servicio en línea · Disponibilidad 24 h | Disponibilidad ≥ 99 % |
| Latencia p95 | ≤ 500 ms (tiempo dentro del servidor) |
| Errores 5xx | < 1 % de las respuestas |
| Versión desplegada | Versión y commit en producción |
| Peticiones, códigos HTTP, intentos, memoria, tiempo en línea | Uso y salud del servicio |

El plan gratuito guarda 14 días de métricas.
