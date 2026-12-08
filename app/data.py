"""Datos de demostración (sin base de datos).

La app móvil de Órbita Kids trabaja hoy con datos de demostración en el
teléfono. Esta API expone ese mismo tipo de datos siguiendo el contrato de
docs/API.md. Todo vive en memoria: al reiniciar el servicio los intentos
registrados se pierden (ver la mejora propuesta en la ficha técnica).
"""

from __future__ import annotations

import threading
from copy import deepcopy
from datetime import UTC, datetime

MISIONES: list[dict] = [
    {
        "id": "m-01",
        "titulo": "Sumas con apoyo visual",
        "planeta": "Luna",
        "materia": "matematicas",
        "grado": 1,
        "preguntas": 5,
        "estrellas_max": 3,
    },
    {
        "id": "m-02",
        "titulo": "Selección de respuestas",
        "planeta": "Marte",
        "materia": "matematicas",
        "grado": 1,
        "preguntas": 5,
        "estrellas_max": 3,
    },
    {
        "id": "m-03",
        "titulo": "Cuenta las estrellas",
        "planeta": "Júpiter",
        "materia": "matematicas",
        "grado": 1,
        "preguntas": 6,
        "estrellas_max": 3,
    },
    {
        "id": "m-04",
        "titulo": "Restas en órbita",
        "planeta": "Saturno",
        "materia": "matematicas",
        "grado": 2,
        "preguntas": 6,
        "estrellas_max": 3,
    },
    {
        "id": "m-05",
        "titulo": "Palabras del espacio",
        "planeta": "Neptuno",
        "materia": "lectura",
        "grado": 2,
        "preguntas": 5,
        "estrellas_max": 3,
    },
]

ESTUDIANTES: dict[str, dict] = {
    "luna.astro": {
        "id": "luna.astro",
        "nombre": "Luna",
        "grado": 1,
        "grupo": "ORB-2A7K",
    },
    "teo.cosmos": {
        "id": "teo.cosmos",
        "nombre": "Teo",
        "grado": 2,
        "grupo": "ORB-2A7K",
    },
}


def calcular_estrellas(aciertos: int, total: int) -> int:
    """3 estrellas con 90 % o más, 2 con 70 %, 1 con 40 %, 0 debajo."""
    if total <= 0:
        return 0
    porcentaje = aciertos / total
    if porcentaje >= 0.9:
        return 3
    if porcentaje >= 0.7:
        return 2
    if porcentaje >= 0.4:
        return 1
    return 0


class Almacen:
    """Almacén en memoria de intentos, seguro entre hilos."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._intentos: dict[str, dict] = {}

    def misiones(self) -> list[dict]:
        return deepcopy(MISIONES)

    def mision(self, mision_id: str) -> dict | None:
        for mision in MISIONES:
            if mision["id"] == mision_id:
                return deepcopy(mision)
        return None

    def estudiante(self, estudiante_id: str) -> dict | None:
        estudiante = ESTUDIANTES.get(estudiante_id)
        return deepcopy(estudiante) if estudiante else None

    def registrar_intento(
        self, mision_id: str, intento_id: str, estudiante_id: str, aciertos: int, total: int
    ) -> tuple[dict, bool]:
        """Registra un intento. Devuelve (intento, creado).

        Es idempotente: si el teléfono reenvía el mismo intento_id (por ejemplo,
        al sincronizar sin conexión), se devuelve el registro original.
        """
        with self._lock:
            existente = self._intentos.get(intento_id)
            if existente is not None:
                return deepcopy(existente), False
            intento = {
                "intento_id": intento_id,
                "mision_id": mision_id,
                "estudiante_id": estudiante_id,
                "aciertos": aciertos,
                "total": total,
                "porcentaje": round(aciertos * 100 / total) if total else 0,
                "estrellas": calcular_estrellas(aciertos, total),
                "registrado_en": datetime.now(UTC).isoformat(),
            }
            self._intentos[intento_id] = intento
            return deepcopy(intento), True

    def progreso(self, estudiante_id: str) -> dict:
        with self._lock:
            propios = [i for i in self._intentos.values() if i["estudiante_id"] == estudiante_id]
        mejores: dict[str, int] = {}
        for intento in propios:
            actual = mejores.get(intento["mision_id"], 0)
            mejores[intento["mision_id"]] = max(actual, intento["estrellas"])
        return {
            "estudiante_id": estudiante_id,
            "intentos": len(propios),
            "misiones_completadas": len(mejores),
            "misiones_totales": len(MISIONES),
            "estrellas": sum(mejores.values()),
            "estrellas_por_mision": mejores,
        }

    def total_intentos(self) -> int:
        with self._lock:
            return len(self._intentos)

    def reiniciar(self) -> None:
        with self._lock:
            self._intentos.clear()
