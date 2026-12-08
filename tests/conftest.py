import os

# La configuración se lee al importar la app: fijamos el entorno de prueba antes.
os.environ.setdefault("API_KEY", "clave-de-prueba")
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("LOG_LEVEL", "WARNING")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import almacen, app  # noqa: E402

CLAVE = os.environ["API_KEY"]


@pytest.fixture()
def cliente():
    almacen.reiniciar()
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def cabeceras():
    return {"X-API-Key": CLAVE}
