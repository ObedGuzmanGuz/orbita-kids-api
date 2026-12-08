# Monitoreo de la API con Prometheus y Grafana

Prometheus lee `GET /metrics` de la API publicada cada 30 segundos y Grafana muestra el tablero
**«Órbita Kids · API»** con los indicadores de operación y el nivel de servicio objetivo.

## Pasos

1. Edita `prometheus/objetivos.yml` y pon el host de tu servicio de Render
   (por ejemplo `orbita-kids-api.onrender.com`, sin `https://`).
2. Desde esta carpeta:
   ```bash
   docker compose up -d
   ```
3. Abre Grafana en http://localhost:3001 (usuario `admin`, contraseña `orbita123`; también entra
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

> Mientras Prometheus esté corriendo, su lectura cada 30 s mantiene despierto el servicio gratuito
> de Render; al apagarlo, Render vuelve a dormir el servicio tras 15 minutos sin tráfico.

Para regenerar el tablero después de editarlo en código: `python generar_dashboard.py`.
