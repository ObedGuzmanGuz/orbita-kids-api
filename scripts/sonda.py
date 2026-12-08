#!/usr/bin/env python3
"""Sonda de monitoreo externo: mide disponibilidad y tiempo de respuesta.

Hace varias peticiones a /health y a /api/v1/misiones y calcula los
indicadores de operación definidos en la ficha técnica:
  - disponibilidad (% de respuestas correctas),
  - latencia p50 / p95 / máxima (ms),
  - arranque en frío (si la primera respuesta tardó más de 5 s).

Agrega una fila a reportes/sonda.csv y una tabla al resumen de GitHub Actions.
Sale con código 1 si la disponibilidad queda por debajo del objetivo (SLO),
lo que hace que GitHub avise por correo.

Uso: python scripts/sonda.py https://orbita-kids-api-production.up.railway.app --muestras 10
"""

from __future__ import annotations

import argparse
import csv
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

RUTAS = ("/health", "/api/v1/misiones")


def medir(url: str) -> tuple[bool, float]:
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=90) as resp:
            ok = resp.status == 200
            resp.read()
    except (urllib.error.URLError, TimeoutError, ConnectionError):
        ok = False
    return ok, (time.perf_counter() - inicio) * 1000


def percentil(valores: list[float], p: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    indice = min(len(ordenados) - 1, max(0, round(p / 100 * len(ordenados)) - 1))
    return ordenados[indice]


def main() -> int:
    parser = argparse.ArgumentParser(description="Sonda de disponibilidad y latencia")
    parser.add_argument("url")
    parser.add_argument("--muestras", type=int, default=10)
    parser.add_argument("--slo-disponibilidad", type=float, default=99.0)
    parser.add_argument("--slo-p95-ms", type=float, default=500.0)
    parser.add_argument("--csv", default="reportes/sonda.csv")
    args = parser.parse_args()
    base = args.url.rstrip("/")

    primera_ok, primera_ms = medir(f"{base}/health")
    arranque_en_frio = primera_ms > 5000

    resultados: list[tuple[bool, float]] = []
    for i in range(args.muestras):
        resultados.append(medir(f"{base}{RUTAS[i % len(RUTAS)]}"))
        time.sleep(0.5)

    correctas = [ms for ok, ms in resultados if ok]
    disponibilidad = 100 * len(correctas) / len(resultados) if resultados else 0.0
    p50 = statistics.median(correctas) if correctas else 0.0
    p95 = percentil(correctas, 95)
    maximo = max(correctas) if correctas else 0.0
    ahora = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")

    cumple_disp = disponibilidad >= args.slo_disponibilidad
    cumple_lat = p95 <= args.slo_p95_ms
    print(f"{ahora}  {base}")
    print(f"  primera petición: {primera_ms:.0f} ms (arranque en frío: {arranque_en_frio})")
    print(f"  disponibilidad: {disponibilidad:.1f} % (objetivo ≥ {args.slo_disponibilidad} %)")
    print(f"  latencia p50 {p50:.0f} ms · p95 {p95:.0f} ms · máx {maximo:.0f} ms")

    Path(args.csv).parent.mkdir(parents=True, exist_ok=True)
    nuevo = not Path(args.csv).exists()
    with open(args.csv, "a", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        if nuevo:
            escritor.writerow(
                ["fecha", "primera_ms", "arranque_en_frio", "disponibilidad", "p50", "p95", "max"]
            )
        escritor.writerow(
            [
                ahora,
                round(primera_ms),
                arranque_en_frio,
                round(disponibilidad, 1),
                round(p50),
                round(p95),
                round(maximo),
            ]
        )

    destino = os.getenv("GITHUB_STEP_SUMMARY")
    if destino:
        marca = {True: "✅", False: "⚠️"}
        with open(destino, "a", encoding="utf-8") as f:
            f.write(
                f"### Sonda de monitoreo · {ahora}\n\n"
                "| Indicador | Valor | Objetivo |\n|---|---|---|\n"
                f"| Disponibilidad | {disponibilidad:.1f} % {marca[cumple_disp]} "
                f"| ≥ {args.slo_disponibilidad} % |\n"
                f"| Latencia p95 | {p95:.0f} ms {marca[cumple_lat]} "
                f"| ≤ {args.slo_p95_ms:.0f} ms |\n"
                f"| Latencia p50 | {p50:.0f} ms | — |\n"
                f"| Primera petición | {primera_ms:.0f} ms "
                f"{'(arranque en frío)' if arranque_en_frio else ''} | — |\n\n"
            )
    if not primera_ok and not correctas:
        print("✘ El servicio no responde")
        return 1
    return 0 if cumple_disp else 1


if __name__ == "__main__":
    sys.exit(main())
