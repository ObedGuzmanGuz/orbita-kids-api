#!/usr/bin/env python3
"""Genera el tablero de Grafana «Órbita Kids · API» (grafana/dashboards/*.json).

Se genera con código para que el tablero quede versionado y sea reproducible.
Uso: python monitoreo/generar_dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus-api"}
JOB = 'job="orbita-kids-api"'
_id = 0


def panel(titulo, tipo, exprs, x, y, w, h, unidad=None, descripcion="", extra=None):
    global _id
    _id += 1
    p = {
        "id": _id,
        "title": titulo,
        "description": descripcion,
        "type": tipo,
        "datasource": DS,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "targets": [
            {"refId": chr(65 + i), "datasource": DS, "expr": e, "legendFormat": leyenda}
            for i, (e, leyenda) in enumerate(exprs)
        ],
        "fieldConfig": {"defaults": {}, "overrides": []},
        "options": {},
    }
    if unidad:
        p["fieldConfig"]["defaults"]["unit"] = unidad
    if extra:
        for clave, valor in extra.items():
            if clave == "defaults":
                p["fieldConfig"]["defaults"].update(valor)
            else:
                p[clave] = valor
    return p


def umbrales(*pasos):
    return {
        "thresholds": {"mode": "absolute", "steps": [{"color": c, "value": v} for v, c in pasos]}
    }


paneles = [
    panel(
        "Servicio en línea",
        "stat",
        [(f"up{{{JOB}}}", "")],
        0,
        0,
        4,
        5,
        descripcion="1 = Prometheus pudo leer /metrics en el último intervalo.",
        extra={
            "defaults": {
                **umbrales((None, "red"), (1, "green")),
                "mappings": [
                    {
                        "type": "value",
                        "options": {"0": {"text": "Caído"}, "1": {"text": "En línea"}},
                    }
                ],
            },
            "options": {"colorMode": "background", "graphMode": "none"},
        },
    ),
    panel(
        "Disponibilidad (24 h) · objetivo ≥ 99 %",
        "stat",
        [(f"avg_over_time(up{{{JOB}}}[24h]) * 100", "")],
        4,
        0,
        5,
        5,
        "percent",
        descripcion="Porcentaje de lecturas correctas de /metrics en 24 h (indicador 1).",
        extra={
            "defaults": {**umbrales((None, "red"), (95, "orange"), (99, "green")), "decimals": 2}
        },
    ),
    panel(
        "Latencia p95 · objetivo ≤ 500 ms",
        "stat",
        [
            (
                "histogram_quantile(0.95, sum by (le) "
                f"(rate(http_request_duration_seconds_bucket{{{JOB}}}[5m])))",
                "",
            )
        ],
        9,
        0,
        5,
        5,
        "s",
        descripcion="Tiempo dentro del servidor para el 95 % de las peticiones (indicador 2).",
        extra={"defaults": umbrales((None, "green"), (0.3, "orange"), (0.5, "red"))},
    ),
    panel(
        "Errores 5xx · objetivo < 1 %",
        "stat",
        [
            (
                f'sum(rate(http_requests_total{{{JOB},status=~"5.."}}[5m])) / '
                f"clamp_min(sum(rate(http_requests_total{{{JOB}}}[5m])), 1e-9) * 100",
                "",
            )
        ],
        14,
        0,
        5,
        5,
        "percent",
        descripcion="Porcentaje de respuestas con error del servidor (indicador 3).",
        extra={"defaults": {**umbrales((None, "green"), (1, "red")), "decimals": 2}},
    ),
    panel(
        "Versión desplegada",
        "stat",
        [(f"orbita_api_info{{{JOB}}}", "v{{version}} · {{commit}}")],
        19,
        0,
        5,
        5,
        extra={
            "options": {
                "textMode": "name",
                "colorMode": "none",
                "graphMode": "none",
                "reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
            }
        },
    ),
    panel(
        "Peticiones por segundo por ruta",
        "timeseries",
        [(f"sum by (path) (rate(http_requests_total{{{JOB}}}[5m]))", "{{path}}")],
        0,
        5,
        12,
        8,
        "reqps",
    ),
    panel(
        "Latencia p50 / p95 / p99",
        "timeseries",
        [
            (
                f"histogram_quantile({q}, sum by (le) "
                f"(rate(http_request_duration_seconds_bucket{{{JOB}}}[5m])))",
                f"p{int(q * 100)}",
            )
            for q in (0.5, 0.95, 0.99)
        ],
        12,
        5,
        12,
        8,
        "s",
    ),
    panel(
        "Respuestas por código HTTP",
        "timeseries",
        [(f"sum by (status) (rate(http_requests_total{{{JOB}}}[5m]))", "{{status}}")],
        0,
        13,
        12,
        8,
        "reqps",
    ),
    panel(
        "Intentos de misión registrados",
        "timeseries",
        [
            (
                f"sum by (mision_id) (increase(orbita_intentos_registrados_total{{{JOB}}}[1h]))",
                "{{mision_id}}",
            )
        ],
        12,
        13,
        12,
        8,
    ),
    panel(
        "Tiempo desde el último arranque (reinicios / arranques en frío)",
        "timeseries",
        [(f"time() - orbita_api_start_time_seconds{{{JOB}}}", "uptime")],
        0,
        21,
        12,
        7,
        "s",
    ),
    panel(
        "Memoria del proceso",
        "timeseries",
        [(f"process_resident_memory_bytes{{{JOB}}}", "RSS")],
        12,
        21,
        12,
        7,
        "bytes",
    ),
]

tablero = {
    "uid": "orbita-kids-api",
    "title": "Órbita Kids · API",
    "tags": ["orbita-kids", "api", "slo"],
    "timezone": "browser",
    "refresh": "30s",
    "time": {"from": "now-6h", "to": "now"},
    "schemaVersion": 39,
    "version": 1,
    "editable": True,
    "panels": paneles,
    "templating": {"list": []},
    "annotations": {"list": []},
}

destino = Path(__file__).resolve().parent / "grafana" / "dashboards" / "orbita-kids-api.json"
destino.write_text(json.dumps(tablero, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Tablero escrito en {destino}")
