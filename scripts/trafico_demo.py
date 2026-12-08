#!/usr/bin/env python3
"""Genera tráfico de demostración contra la API para que el tablero tenga datos.

Simula estudiantes que consultan misiones y su progreso y registran intentos.
También provoca algunas respuestas 401 y 404 a propósito, para que se vean en
la gráfica de códigos HTTP. Nunca provoca errores 5xx.

Uso:
  python scripts/trafico_demo.py https://orbita-kids-api-production.up.railway.app --minutos 10
  API_KEY=... python scripts/trafico_demo.py <url>   # con clave, también registra intentos
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter

MISIONES = ["m-01", "m-02", "m-03", "m-04", "m-05"]
ESTUDIANTES = ["luna.astro", "teo.cosmos"]


def pedir(url: str, metodo: str = "GET", cuerpo: dict | None = None, clave: str | None = None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(url, data=datos, method=metodo)
    req.add_header("User-Agent", "orbita-trafico-demo")
    if datos is not None:
        req.add_header("Content-Type", "application/json")
    if clave:
        req.add_header("X-API-Key", clave)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            resp.read()
            return resp.status
    except urllib.error.HTTPError as err:
        return err.code
    except (urllib.error.URLError, TimeoutError):
        return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Tráfico de demostración para el tablero")
    parser.add_argument("url")
    parser.add_argument("--minutos", type=float, default=10)
    parser.add_argument("--pausa", type=float, default=1.0, help="Segundos entre peticiones")
    parser.add_argument("--api-key", default=os.getenv("API_KEY"))
    args = parser.parse_args()

    base = args.url.rstrip("/")
    fin = time.monotonic() + args.minutos * 60
    codigos: Counter[int] = Counter()
    print(f"Generando tráfico en {base} durante {args.minutos} min…")
    while time.monotonic() < fin:
        mision = random.choice(MISIONES)
        estudiante = random.choice(ESTUDIANTES)
        accion = random.random()
        if accion < 0.30:
            codigo = pedir(f"{base}/api/v1/misiones")
        elif accion < 0.50:
            codigo = pedir(f"{base}/api/v1/misiones/{mision}")
        elif accion < 0.65:
            codigo = pedir(f"{base}/api/v1/estudiantes/{estudiante}/progreso")
        elif accion < 0.85 and args.api_key:
            total = 5
            cuerpo = {
                "intento_id": str(uuid.uuid4()),
                "estudiante_id": estudiante,
                "aciertos": random.randint(1, total),
                "total": total,
            }
            codigo = pedir(
                f"{base}/api/v1/misiones/{mision}/intentos", "POST", cuerpo, args.api_key
            )
        elif accion < 0.92:
            codigo = pedir(f"{base}/health")
        elif accion < 0.96:
            codigo = pedir(f"{base}/api/v1/misiones/m-99")  # 404 a propósito
        else:
            cuerpo = {"estudiante_id": estudiante, "aciertos": 1, "total": 5}
            codigo = pedir(f"{base}/api/v1/misiones/{mision}/intentos", "POST", cuerpo)  # 401
        codigos[codigo] += 1
        time.sleep(args.pausa * random.uniform(0.5, 1.5))

    total = sum(codigos.values())
    print(f"{total} peticiones: " + ", ".join(f"{c}: {n}" for c, n in sorted(codigos.items())))
    resumen = os.getenv("GITHUB_STEP_SUMMARY")
    if resumen:
        with open(resumen, "a", encoding="utf-8") as f:
            f.write(f"### Tráfico de demostración\n\n{total} peticiones en {args.minutos} min\n\n")
            f.write("| Código | Peticiones |\n|---|---|\n")
            for c, n in sorted(codigos.items()):
                f.write(f"| {c} | {n} |\n")
    return 1 if codigos.get(0, 0) > total / 2 else 0


if __name__ == "__main__":
    sys.exit(main())
