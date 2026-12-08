#!/usr/bin/env python3
"""Genera el tablero de Grafana «Órbita Kids · API» en dos versiones:

- grafana/dashboards/orbita-kids-api.json: para el Grafana local de docker-compose.
- grafana-cloud/orbita-kids-api.json: para importarlo en Grafana Cloud
  (Dashboards → New → Import); al importarlo se elige la fuente Prometheus.

Se genera con código para que el tablero quede versionado y sea reproducible.
Uso: python monitoreo/generar_dashboard.py
"""

from __future__ import annotations

import json
from pathlib import Path

DS = {"type": "prometheus", "uid": "prometheus-api"}
# Coincide con el job local ("orbita-kids-api") y con el de Grafana Cloud
# ("integrations/metrics_endpoint/<id>-…-orbita-kids-api").
J = 'job=~".*orbita-kids-api.*"'

API = "https://orbita-kids-api-production.up.railway.app"
REPO = "https://github.com/ObedGuzmanGuz/orbita-kids-api"

# Paleta de Órbita Kids
INDIGO = "#5B5BD6"
TURQUESA = "#14B8A6"
AMBAR = "#F59E0B"
CORAL = "#EF4444"
VERDE = "#22C55E"
LILA = "#A78BFA"

REDUCIR = {"calcs": ["lastNotNull"], "fields": "", "values": False}
_id = 0


def _siguiente_id() -> int:
    global _id
    _id += 1
    return _id


def umbrales(*pasos):
    return {"mode": "absolute", "steps": [{"color": c, "value": v} for v, c in pasos]}


def panel(tipo, titulo, exprs, pos, descripcion="", defaults=None, opciones=None, overrides=None):
    x, y, w, h = pos
    targets = []
    for i, e in enumerate(exprs):
        expr, leyenda, *resto = e
        t = {"refId": chr(65 + i), "datasource": DS, "expr": expr, "legendFormat": leyenda}
        if resto and resto[0] == "instant":
            t["instant"] = True
            t["range"] = False
        targets.append(t)
    return {
        "id": _siguiente_id(),
        "type": tipo,
        "title": titulo,
        "description": descripcion,
        "datasource": DS,
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "targets": targets,
        "fieldConfig": {"defaults": defaults or {}, "overrides": overrides or []},
        "options": opciones or {},
    }


def fila(titulo, y):
    return {
        "id": _siguiente_id(),
        "type": "row",
        "title": titulo,
        "collapsed": False,
        "gridPos": {"x": 0, "y": y, "w": 24, "h": 1},
        "panels": [],
    }


def stat(titulo, exprs, pos, unidad=None, color=None, grafica=True, desc="", extra=None):
    defaults = {"color": {"mode": "fixed", "fixedColor": color}} if color else {}
    if unidad:
        defaults["unit"] = unidad
    defaults.update(extra or {})
    return panel(
        "stat",
        titulo,
        exprs,
        pos,
        desc,
        defaults,
        {
            "reduceOptions": REDUCIR,
            "colorMode": "value",
            "graphMode": "area" if grafica else "none",
            "justifyMode": "center",
            "textMode": "value",
            "orientation": "auto",
        },
    )


def medidor(titulo, expr, pos, unidad, minimo, maximo, pasos, desc="", decimales=None):
    defaults = {"unit": unidad, "min": minimo, "max": maximo, "thresholds": umbrales(*pasos)}
    if decimales is not None:
        defaults["decimals"] = decimales
    defaults["color"] = {"mode": "thresholds"}
    return panel(
        "gauge",
        titulo,
        [(expr, "")],
        pos,
        desc,
        defaults,
        {"reduceOptions": REDUCIR, "showThresholdMarkers": True, "showThresholdLabels": False},
    )


def serie(
    titulo,
    exprs,
    pos,
    unidad,
    desc="",
    apilado=False,
    barras=False,
    overrides=None,
    umbral=None,
    calcs=("mean", "max"),
):
    custom = {
        "drawStyle": "bars" if barras else "line",
        "lineInterpolation": "smooth",
        "lineWidth": 2,
        "fillOpacity": 70 if barras else 22,
        "gradientMode": "opacity",
        "showPoints": "never",
        "spanNulls": True,
        "stacking": {"mode": "normal" if apilado else "none", "group": "A"},
        "axisSoftMin": 0,
    }
    defaults = {"unit": unidad, "custom": custom, "color": {"mode": "palette-classic"}}
    if umbral is not None:
        custom["thresholdsStyle"] = {"mode": "dashed"}
        defaults["thresholds"] = umbrales((None, "transparent"), (umbral, CORAL))
    return panel(
        "timeseries",
        titulo,
        exprs,
        pos,
        desc,
        defaults,
        {
            "legend": {"displayMode": "table", "placement": "bottom", "calcs": list(calcs)},
            "tooltip": {"mode": "multi", "sort": "desc"},
        },
        overrides,
    )


def color_serie(nombre_regex, color):
    return {
        "matcher": {"id": "byRegexp", "options": nombre_regex},
        "properties": [{"id": "color", "value": {"mode": "fixed", "fixedColor": color}}],
    }


P95 = (
    f"histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{{{J}}}[5m])))"
)
TOTAL = f"sum(rate(http_requests_total{{{J}}}[5m]))"

encabezado = panel(
    "text",
    "",
    [],
    (0, 0, 24, 3),
    opciones={
        "mode": "markdown",
        "content": (
            "### 🚀 Órbita Kids · API en producción\n"
            "Servicio desplegado en **Railway** con un pipeline de **GitHub Actions** "
            "(pruebas → imagen Docker → despliegue → verificación). "
            "Métricas leídas cada minuto desde `/metrics`.  \n"
            f"[📘 Documentación de la API]({API}/docs) · "
            f"[💚 /health]({API}/health) · "
            f"[🏷️ /version]({API}/version) · "
            f"[📦 Repositorio]({REPO}) · "
            f"[🚢 Versiones liberadas]({REPO}/releases)"
        ),
    },
)
encabezado["transparent"] = True

paneles = [
    encabezado,
    fila("Nivel de servicio (SLO)", 3),
    panel(
        "stat",
        "Estado",
        [(f"max(up{{{J}}}) or max(orbita_api_info{{{J}}})", "")],
        (0, 4, 4, 6),
        "1 = Grafana pudo leer /metrics en la última lectura.",
        {
            "thresholds": umbrales((None, CORAL), (1, VERDE)),
            "color": {"mode": "thresholds"},
            "mappings": [
                {
                    "type": "value",
                    "options": {
                        "0": {"text": "Caído", "color": CORAL},
                        "1": {"text": "En línea", "color": VERDE},
                    },
                }
            ],
        },
        {
            "reduceOptions": REDUCIR,
            "colorMode": "background_solid",
            "graphMode": "none",
            "textMode": "value",
            "justifyMode": "center",
        },
    ),
    medidor(
        "Disponibilidad 24 h · objetivo ≥ 99 %",
        f"avg_over_time(max(up{{{J}}})[24h:1m]) * 100",
        (4, 4, 5, 6),
        "percent",
        95,
        100,
        [(None, CORAL), (99, AMBAR), (99.5, VERDE)],
        "Indicador 1. Porcentaje de lecturas correctas de /metrics en 24 h.",
        decimales=2,
    ),
    medidor(
        "Latencia p95 · objetivo ≤ 500 ms",
        P95,
        (9, 4, 5, 6),
        "s",
        0,
        1,
        [(None, VERDE), (0.3, AMBAR), (0.5, CORAL)],
        "Indicador 2. Tiempo dentro del servidor para el 95 % de las peticiones.",
    ),
    medidor(
        "Errores 5xx · objetivo < 1 %",
        f'(sum(rate(http_requests_total{{{J},status=~"5.."}}[5m])) or vector(0))'
        f" / clamp_min({TOTAL}, 1e-9) * 100",
        (14, 4, 5, 6),
        "percent",
        0,
        5,
        [(None, VERDE), (1, CORAL)],
        "Indicador 3. Porcentaje de respuestas con error del servidor.",
        decimales=2,
    ),
    panel(
        "stat",
        "Versión en producción",
        [(f"max by (version) (orbita_api_info{{{J}}})", "v{{version}}", "instant")],
        (19, 4, 5, 3),
        "Versión que reporta la API en /version.",
        {"color": {"mode": "fixed", "fixedColor": INDIGO}},
        {
            "reduceOptions": REDUCIR,
            "colorMode": "background_solid",
            "graphMode": "none",
            "textMode": "name",
            "justifyMode": "center",
        },
    ),
    panel(
        "stat",
        "Commit",
        [(f"max by (commit) (orbita_api_info{{{J}}})", "{{commit}}", "instant")],
        (19, 7, 5, 3),
        "",
        {"color": {"mode": "fixed", "fixedColor": LILA}},
        {
            "reduceOptions": REDUCIR,
            "colorMode": "value",
            "graphMode": "none",
            "textMode": "name",
            "justifyMode": "center",
        },
    ),
    fila("Tráfico", 10),
    stat(
        "Peticiones (última hora)",
        [(f"sum(increase(http_requests_total{{{J}}}[1h]))", "")],
        (0, 11, 6, 5),
        "short",
        TURQUESA,
        extra={"decimals": 0},
    ),
    stat(
        "Intentos de misión (24 h)",
        [(f"sum(increase(orbita_intentos_registrados_total{{{J}}}[24h])) or vector(0)", "")],
        (6, 11, 6, 5),
        "short",
        AMBAR,
        extra={"decimals": 0},
    ),
    stat(
        "Tiempo en línea",
        [(f"time() - max(orbita_api_start_time_seconds{{{J}}})", "")],
        (12, 11, 6, 5),
        "dtdurations",
        INDIGO,
        grafica=False,
    ),
    stat(
        "Memoria del proceso",
        [(f"max(process_resident_memory_bytes{{{J}}})", "")],
        (18, 11, 6, 5),
        "bytes",
        LILA,
    ),
    serie(
        "Peticiones por segundo, por ruta",
        [(f"sum by (path) (rate(http_requests_total{{{J}}}[5m]))", "{{path}}")],
        (0, 16, 12, 9),
        "reqps",
        apilado=True,
    ),
    serie(
        "Respuestas por código HTTP",
        [(f"sum by (status) (rate(http_requests_total{{{J}}}[5m]))", "{{status}}")],
        (12, 16, 12, 9),
        "reqps",
        apilado=True,
        barras=True,
        overrides=[
            color_serie("2..", VERDE),
            color_serie("4..", AMBAR),
            color_serie("5..", CORAL),
        ],
    ),
    serie(
        "Latencia p50 / p95 / p99 (línea roja = objetivo 500 ms)",
        [
            (
                f"histogram_quantile({q}, sum by (le) "
                f"(rate(http_request_duration_seconds_bucket{{{J}}}[5m])))",
                f"p{int(q * 100)}",
            )
            for q in (0.5, 0.95, 0.99)
        ],
        (0, 25, 12, 9),
        "s",
        umbral=0.5,
        overrides=[
            color_serie("p50", TURQUESA),
            color_serie("p95", INDIGO),
            color_serie("p99", LILA),
        ],
    ),
    panel(
        "bargauge",
        "Latencia p95 por ruta",
        [
            (
                "histogram_quantile(0.95, sum by (le, path) "
                f"(rate(http_request_duration_seconds_bucket{{{J}}}[15m])))",
                "{{path}}",
            )
        ],
        (12, 25, 12, 9),
        "Qué ruta tarda más (últimos 15 minutos).",
        {
            "unit": "s",
            "min": 0,
            "max": 0.5,
            "thresholds": umbrales((None, VERDE), (0.3, AMBAR), (0.5, CORAL)),
            "color": {"mode": "continuous-GrYlRd"},
        },
        {
            "reduceOptions": REDUCIR,
            "displayMode": "gradient",
            "orientation": "horizontal",
            "showUnfilled": True,
            "valueMode": "color",
        },
    ),
    panel(
        "piechart",
        "Reparto de peticiones por ruta (última hora)",
        [(f"sum by (path) (increase(http_requests_total{{{J}}}[1h]))", "{{path}}", "instant")],
        (0, 34, 12, 9),
        "",
        {"color": {"mode": "palette-classic"}, "unit": "short", "decimals": 0},
        {
            "reduceOptions": REDUCIR,
            "pieType": "donut",
            "displayLabels": ["percent"],
            "legend": {
                "displayMode": "table",
                "placement": "right",
                "values": ["value", "percent"],
            },
            "tooltip": {"mode": "single"},
        },
    ),
    panel(
        "bargauge",
        "Intentos registrados por misión (24 h)",
        [
            (
                f"sum by (mision_id) (increase(orbita_intentos_registrados_total{{{J}}}[24h]))",
                "{{mision_id}}",
                "instant",
            )
        ],
        (12, 34, 12, 9),
        "Intentos de las misiones enviados por la app (POST /api/v1/misiones/{id}/intentos).",
        {"unit": "short", "decimals": 0, "min": 0, "color": {"mode": "continuous-BlPu"}},
        {
            "reduceOptions": REDUCIR,
            "displayMode": "lcd",
            "orientation": "horizontal",
            "showUnfilled": True,
            "valueMode": "color",
        },
    ),
    fila("Recursos y reinicios", 43),
    serie(
        "Memoria del proceso",
        [(f"max(process_resident_memory_bytes{{{J}}})", "RSS")],
        (0, 44, 12, 7),
        "bytes",
        overrides=[color_serie("RSS", LILA)],
        calcs=("lastNotNull", "max"),
    ),
    serie(
        "Tiempo desde el último arranque (cae a 0 en cada reinicio o despliegue)",
        [(f"time() - max(orbita_api_start_time_seconds{{{J}}})", "tiempo en línea")],
        (12, 44, 12, 7),
        "s",
        overrides=[color_serie("tiempo en línea", INDIGO)],
        calcs=("lastNotNull",),
    ),
]

tablero = {
    "uid": "orbita-kids-api",
    "title": "Órbita Kids · API",
    "description": "Disponibilidad, latencia, errores y uso de la API de Órbita Kids.",
    "tags": ["orbita-kids", "api", "slo", "railway"],
    "timezone": "browser",
    "refresh": "30s",
    "time": {"from": "now-1h", "to": "now"},
    "graphTooltip": 1,
    "schemaVersion": 39,
    "version": 2,
    "editable": True,
    "links": [
        {"title": "API /docs", "type": "link", "url": f"{API}/docs", "targetBlank": True},
        {"title": "Repositorio", "type": "link", "url": REPO, "targetBlank": True},
    ],
    "panels": paneles,
    "templating": {"list": []},
    "annotations": {"list": []},
}

base = Path(__file__).resolve().parent
local = base / "grafana" / "dashboards" / "orbita-kids-api.json"
local.write_text(json.dumps(tablero, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Tablero local escrito en {local}")

# Versión para Grafana Cloud: la fuente de datos se elige al importar, y un uid
# fijo permite volver a importarlo encima («Overwrite») sin duplicarlo.
texto = json.dumps(tablero, indent=2, ensure_ascii=False)
texto = texto.replace('"uid": "prometheus-api"', '"uid": "${DS_PROMETHEUS}"')
nube = json.loads(texto)
nube["uid"] = "orbita-kids-api-cloud"
nube["__inputs"] = [
    {
        "name": "DS_PROMETHEUS",
        "label": "Prometheus",
        "description": "Fuente Prometheus de Grafana Cloud (grafanacloud-…-prom)",
        "type": "datasource",
        "pluginId": "prometheus",
        "pluginName": "Prometheus",
    }
]
destino = base / "grafana-cloud" / "orbita-kids-api.json"
destino.parent.mkdir(exist_ok=True)
destino.write_text(json.dumps(nube, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Tablero para Grafana Cloud escrito en {destino}")
