#!/usr/bin/env python3
"""Verificación posterior al despliegue.

1. Espera a que la URL pública responda con el commit recién desplegado
   (/version). Tolera el arranque en frío y el tiempo de build de Railway.
2. Corre las pruebas de humo contra la URL pública.

Uso:
  python scripts/verify_deploy.py https://orbita-kids-api-production.up.railway.app --commit <sha>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import smoke_test  # noqa: E402


def commit_publicado(base: str) -> str | None:
    try:
        with urllib.request.urlopen(f"{base}/version", timeout=60) as resp:
            return json.loads(resp.read().decode()).get("commit")
    except Exception as exc:  # noqa: BLE001 - mientras arranca puede fallar de muchas formas
        print(f"  aún no responde: {type(exc).__name__}")
        return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica un despliegue en Railway")
    parser.add_argument("url")
    parser.add_argument("--commit", required=True, help="SHA que debe quedar publicado")
    parser.add_argument("--timeout", type=int, default=900, help="Segundos máximos de espera")
    parser.add_argument("--intervalo", type=int, default=20)
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--salida", default="reportes/verificacion.json")
    args = parser.parse_args()

    base = args.url.rstrip("/")
    inicio = time.monotonic()
    print(f"Esperando a que {base} publique el commit {args.commit[:12]}…")
    while True:
        actual = commit_publicado(base)
        transcurrido = time.monotonic() - inicio
        if actual == args.commit:
            print(f"✔ Versión nueva en línea tras {transcurrido:.0f} s")
            segundos_en_linea = round(transcurrido, 1)
            break
        if actual:
            print(f"  sigue en línea el commit {actual[:12]} ({transcurrido:.0f} s)")
        if transcurrido > args.timeout:
            print(
                "✘ La versión nueva no quedó en línea a tiempo. Si su /health falló,\n"
                "  Railway mantiene la versión anterior; revisa los registros del despliegue."
            )
            return 1
        time.sleep(args.intervalo)

    resultados = smoke_test.ejecutar(
        base, args.api_key, args.commit, os.getenv("METRICS_TOKEN") or None
    )
    smoke_test.escribir_resumen(base, resultados)
    Path(args.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(args.salida).write_text(
        json.dumps(
            {
                "url": base,
                "commit": args.commit,
                "segundos_hasta_en_linea": segundos_en_linea,
                "resultados": resultados,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return 0 if all(r["ok"] for r in resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
