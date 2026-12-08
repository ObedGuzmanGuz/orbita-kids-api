# Monitoreo de la API con Prometheus y Grafana (local)

> El monitoreo publicado, con enlace público, está en Grafana Cloud: ver [GRAFANA_CLOUD.md](GRAFANA_CLOUD.md).

Prometheus lee `GET /metrics` de la API publicada cada 30 segundos y Grafana muestra el tablero
**«Órbita Kids · API»** con los indicadores de operación y el nivel de servicio objetivo.

## Pasos

1. Edita `prometheus/objetivos.yml` y pon el host de tu servicio de Railway
   (por ejemplo `orbita-kids-api-production.up.railway.app`, sin `https://`).
2. Si la API tiene `METRICS_TOKEN`, crea `prometheus/metrics_token.txt` con ese valor
   (el archivo está en `.gitignore`).
3. Desde esta carpeta:
   ```bash
   docker compose up -d
   ```
4. Abre Grafana en http://localhost:3001 (usuario `admin`, contraseña `orbita123`; también entra
   como lector sin contraseña). Prometheus queda en http://localhost:9091.

Se usan los puertos 3001 y 9091 para no chocar con el monitoreo de la app móvil (3000 y 9090).

## Qué muestra el tablero

| Panel | Indicador |
|---|---|
| Servicio en línea / Disponibilidad 24 h | Disponibilidad · objetivo ≥ 99 % |
| Latencia p95 | Tiempo de respuesta · objetivo ≤ 500 ms |
| Errores 5xx | Tasa de errores · objetivo < 1 % |
| Versión desplegada | Versión y commit que reporta la API |
| Peticiones, códigos HTTP, intentos registrados | Uso de la API |
| Tiempo desde el último arranque | Reinicios y arranques en frío |

Las reglas de `prometheus/alertas.yml` marcan cuándo se incumple el objetivo
(Prometheus → *Alerts*).

> En el plan gratuito de Railway (después de la prueba de 30 días) el servicio se duerme cuando no
> recibe tráfico; mientras Prometheus esté corriendo, su lectura cada 30 s lo mantiene despierto.

Para regenerar el tablero después de editarlo en código: `python generar_dashboard.py`.


## Integrantes del equipo

| Integrante | Rol |
|---|---|
| Yazmin Gutiérrez Hernández | Líder del equipo y Frontend |
| Michelle Castro Otero | Backend |
| Obed Guzmán Flores | Backend y Documentación |
| Citlalli Pérez Dionicio | QA (Pruebas de calidad) |
| Jennifer Bautista Barrios | Documentación |
