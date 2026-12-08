#!/usr/bin/env python3
"""Convierte los reportes de pytest (JUnit) y de cobertura en una tabla
para el resumen del job de GitHub Actions (evidencia de las pruebas).

Uso: python scripts/resumen_pruebas.py reportes/pruebas.xml reportes/cobertura.xml
"""

from __future__ import annotations

import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def main() -> int:
    junit = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("reportes/pruebas.xml")
    cobertura = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("reportes/cobertura.xml")
    lineas = ["### Pruebas automatizadas", ""]

    if junit.exists():
        raiz = ET.parse(junit).getroot()
        suite = raiz if raiz.tag == "testsuite" else raiz.find("testsuite")
        total = int(suite.get("tests", 0))
        fallas = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
        omitidas = int(suite.get("skipped", 0))
        tiempo = float(suite.get("time", 0))
        lineas += [
            "| Total | Correctas | Fallidas | Omitidas | Tiempo |",
            "|---|---|---|---|---|",
            f"| {total} | {total - fallas - omitidas} | {fallas} | {omitidas} | {tiempo:.2f} s |",
        ]
        for caso in suite.iter("testcase"):
            if caso.find("failure") is not None or caso.find("error") is not None:
                lineas.append(f"- ❌ `{caso.get('classname')}::{caso.get('name')}`")
    else:
        lineas.append("No se generó el reporte de pruebas.")

    if cobertura.exists():
        tasa = float(ET.parse(cobertura).getroot().get("line-rate", 0)) * 100
        lineas += ["", f"**Cobertura de código:** {tasa:.1f} %"]

    texto = "\n".join(lineas) + "\n"
    print(texto)
    destino = os.getenv("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
