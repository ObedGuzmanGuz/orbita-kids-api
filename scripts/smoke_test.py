#!/usr/bin/env python3
"""Pruebas de humo contra una instancia en ejecución de la API.

Se usan en tres momentos del pipeline:
  1. contra el contenedor recién construido (dentro de GitHub Actions),
  2. contra la URL pública después de desplegar en Railway,
  3. a mano, para comprobar el servicio en cualquier momento.

Solo usa la biblioteca estándar, así que corre igual en Windows, Linux o CI.

Uso:
  python scripts/smoke_test.py https://orbita-kids-api-production.up.railway.app
  python scripts/smoke_test.py http://localhost:8000 --api-key CLAVE --salida reportes/smoke.json
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path


def pedir(url: str, metodo: str = "GET", cuerpo: dict | None = None, cabeceras: dict | None = None):
    datos = json.dumps(cuerpo).encode() if cuerpo is not None else None
    req = urllib.request.Request(url, data=datos, method=metodo)
    req.add_header("User-Agent", "orbita-smoke-test")
    if datos is not None:
        req.add_header("Content-Type", "application/json")
    for clave, valor in (cabeceras or {}).items():
        req.add_header(clave, valor)
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            texto = resp.read().decode()
            codigo = resp.status
    except urllib.error.HTTPError as err:
        texto = err.read().decode(errors="replace")
        codigo = err.code
    ms = (time.perf_counter() - inicio) * 1000
    return codigo, texto, ms


def ejecutar(
    base: str,
    api_key: str | None,
    commit_esperado: str | None,
    metrics_token: str | None = None,
) -> list[dict]:
    base = base.rstrip("/")
    resultados: list[dict] = []

    def prueba(nombre: str, funcion) -> None:
        try:
            ok, detalle, ms = funcion()
        except Exception as exc:  # noqa: BLE001 - se reporta cualquier falla
            ok, detalle, ms = False, f"{type(exc).__name__}: {exc}", None
        resultados.append({"prueba": nombre, "ok": ok, "detalle": detalle, "ms": ms})
        marca = "OK  " if ok else "FALLA"
        tiempo = f"{ms:7.1f} ms" if ms is not None else "     -    "
        print(f"[{marca}] {tiempo}  {nombre}: {detalle}")

    def salud():
        codigo, texto, ms = pedir(f"{base}/health")
        return codigo == 200 and json.loads(texto).get("status") == "ok", f"HTTP {codigo}", ms

    def listo():
        codigo, texto, ms = pedir(f"{base}/ready")
        return codigo == 200, f"HTTP {codigo} {texto[:80]}", ms

    def version():
        codigo, texto, ms = pedir(f"{base}/version")
        datos = json.loads(texto)
        ok = codigo == 200 and bool(datos.get("version"))
        detalle = f"v{datos.get('version')} commit {str(datos.get('commit'))[:12]}"
        if commit_esperado:
            ok = ok and datos.get("commit") == commit_esperado
            detalle += f" (esperado {commit_esperado[:12]})"
        return ok, detalle, ms

    def misiones():
        codigo, texto, ms = pedir(f"{base}/api/v1/misiones")
        total = json.loads(texto).get("total", 0) if codigo == 200 else 0
        return codigo == 200 and total > 0, f"HTTP {codigo}, {total} misiones", ms

    def metricas():
        if metrics_token:
            cabeceras = {"Authorization": f"Bearer {metrics_token}"}
            codigo, texto, ms = pedir(f"{base}/metrics", cabeceras=cabeceras)
            ok = codigo == 200 and "http_requests_total" in texto
            return ok, f"HTTP {codigo} con token", ms
        # Sin token: se acepta 200 (abierto) o 401 (protegido con METRICS_TOKEN).
        codigo, texto, ms = pedir(f"{base}/metrics")
        if codigo == 401:
            return True, "HTTP 401 (protegido con token)", ms
        return codigo == 200 and "http_requests_total" in texto, f"HTTP {codigo}", ms

    def sin_clave():
        cuerpo = {"estudiante_id": "luna.astro", "aciertos": 1, "total": 5}
        codigo, _, ms = pedir(f"{base}/api/v1/misiones/m-01/intentos", "POST", cuerpo)
        return codigo == 401, f"HTTP {codigo} (se espera 401)", ms

    def intento():
        cuerpo = {
            "intento_id": f"smoke-{uuid.uuid4()}",
            "estudiante_id": "luna.astro",
            "aciertos": 4,
            "total": 5,
        }
        codigo, texto, ms = pedir(
            f"{base}/api/v1/misiones/m-01/intentos", "POST", cuerpo, {"X-API-Key": api_key}
        )
        estrellas = json.loads(texto).get("estrellas") if codigo == 201 else None
        return codigo == 201 and estrellas == 2, f"HTTP {codigo}, estrellas={estrellas}", ms

    prueba("GET /health", salud)
    prueba("GET /ready", listo)
    prueba("GET /version", version)
    prueba("GET /api/v1/misiones", misiones)
    prueba("GET /metrics", metricas)
    prueba("POST intento sin clave", sin_clave)
    if api_key:
        prueba("POST intento con clave", intento)
    return resultados


def escribir_resumen(base: str, resultados: list[dict]) -> None:
    """Agrega una tabla al resumen del job en GitHub Actions (evidencia)."""
    destino = os.getenv("GITHUB_STEP_SUMMARY")
    if not destino:
        return
    lineas = [f"### Pruebas de humo · `{base}`", "", "| Prueba | Resultado | ms | Detalle |"]
    lineas.append("|---|---|---|---|")
    for r in resultados:
        ms = f"{r['ms']:.1f}" if r["ms"] is not None else "-"
        estado = "✅" if r["ok"] else "❌"
        lineas.append(f"| {r['prueba']} | {estado} | {ms} | {r['detalle']} |")
    with open(destino, "a", encoding="utf-8") as f:
        f.write("\n".join(lineas) + "\n\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("url", help="URL base, por ejemplo http://localhost:8000")
    parser.add_argument("--api-key", default=os.getenv("API_KEY"), help="Clave para el POST")
    parser.add_argument("--commit", help="Commit que debe reportar /version")
    parser.add_argument(
        "--metrics-token", default=os.getenv("METRICS_TOKEN"), help="Token de /metrics"
    )
    parser.add_argument("--salida", help="Archivo JSON donde guardar los resultados")
    args = parser.parse_args()

    resultados = ejecutar(args.url, args.api_key, args.commit, args.metrics_token)
    escribir_resumen(args.url, resultados)
    if args.salida:
        Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
        Path(args.salida).write_text(
            json.dumps({"url": args.url, "resultados": resultados}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    fallas = [r for r in resultados if not r["ok"]]
    print(f"\n{len(resultados) - len(fallas)}/{len(resultados)} pruebas correctas")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
