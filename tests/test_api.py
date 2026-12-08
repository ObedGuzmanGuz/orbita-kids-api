"""Pruebas del contrato de la app móvil (prefijo /api/v1)."""

import pytest

from app.data import calcular_estrellas


def test_listar_misiones(cliente):
    r = cliente.get("/api/v1/misiones")
    assert r.status_code == 200
    datos = r.json()
    assert datos["total"] == len(datos["misiones"]) > 0
    campos = {"id", "titulo", "planeta", "materia", "grado", "preguntas", "estrellas_max"}
    assert campos <= set(datos["misiones"][0])


def test_filtrar_misiones_por_grado(cliente):
    r = cliente.get("/api/v1/misiones", params={"grado": 2})
    assert r.status_code == 200
    assert all(m["grado"] == 2 for m in r.json()["misiones"])


def test_obtener_mision_y_404(cliente):
    assert cliente.get("/api/v1/misiones/m-01").json()["id"] == "m-01"
    assert cliente.get("/api/v1/misiones/no-existe").status_code == 404


def test_registrar_intento_requiere_api_key(cliente):
    cuerpo = {"estudiante_id": "luna.astro", "aciertos": 4, "total": 5}
    assert cliente.post("/api/v1/misiones/m-01/intentos", json=cuerpo).status_code == 401
    r = cliente.post("/api/v1/misiones/m-01/intentos", json=cuerpo, headers={"X-API-Key": "mala"})
    assert r.status_code == 401


def test_registrar_intento_y_progreso(cliente, cabeceras):
    cuerpo = {"intento_id": "i-1", "estudiante_id": "luna.astro", "aciertos": 5, "total": 5}
    r = cliente.post("/api/v1/misiones/m-01/intentos", json=cuerpo, headers=cabeceras)
    assert r.status_code == 201
    assert r.json()["estrellas"] == 3
    assert r.json()["porcentaje"] == 100

    progreso = cliente.get("/api/v1/estudiantes/luna.astro/progreso").json()
    assert progreso["intentos"] == 1
    assert progreso["misiones_completadas"] == 1
    assert progreso["estrellas"] == 3


def test_reenviar_mismo_intento_no_lo_duplica(cliente, cabeceras):
    cuerpo = {"intento_id": "i-2", "estudiante_id": "luna.astro", "aciertos": 3, "total": 5}
    primero = cliente.post("/api/v1/misiones/m-02/intentos", json=cuerpo, headers=cabeceras)
    segundo = cliente.post("/api/v1/misiones/m-02/intentos", json=cuerpo, headers=cabeceras)
    assert primero.status_code == 201
    assert segundo.status_code == 200
    assert cliente.get("/api/v1/estudiantes/luna.astro/progreso").json()["intentos"] == 1


@pytest.mark.parametrize(
    "cuerpo",
    [
        {"estudiante_id": "luna.astro", "aciertos": 6, "total": 5},
        {"estudiante_id": "luna.astro", "aciertos": -1, "total": 5},
        {"estudiante_id": "luna.astro", "aciertos": 1, "total": 0},
        {"aciertos": 1, "total": 5},
    ],
)
def test_intento_invalido_da_422(cliente, cabeceras, cuerpo):
    r = cliente.post("/api/v1/misiones/m-01/intentos", json=cuerpo, headers=cabeceras)
    assert r.status_code == 422


def test_intento_con_estudiante_o_mision_inexistente(cliente, cabeceras):
    cuerpo = {"estudiante_id": "nadie", "aciertos": 1, "total": 5}
    r = cliente.post("/api/v1/misiones/m-01/intentos", json=cuerpo, headers=cabeceras)
    assert r.status_code == 404
    cuerpo["estudiante_id"] = "luna.astro"
    r = cliente.post("/api/v1/misiones/m-99/intentos", json=cuerpo, headers=cabeceras)
    assert r.status_code == 404


def test_progreso_estudiante_inexistente(cliente):
    assert cliente.get("/api/v1/estudiantes/nadie/progreso").status_code == 404


@pytest.mark.parametrize(
    ("aciertos", "total", "estrellas"),
    [(5, 5, 3), (9, 10, 3), (7, 10, 2), (4, 10, 1), (3, 10, 0), (0, 0, 0)],
)
def test_calcular_estrellas(aciertos, total, estrellas):
    assert calcular_estrellas(aciertos, total) == estrellas
