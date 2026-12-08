"""Pruebas de las rutas operativas que usa el pipeline y el monitoreo."""

from pathlib import Path


def test_health_responde_ok(cliente):
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_ready_con_configuracion_completa(cliente):
    r = cliente.get("/ready")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"


def test_version_coincide_con_archivo_version(cliente):
    esperado = (Path(__file__).resolve().parent.parent / "VERSION").read_text().strip()
    r = cliente.get("/version")
    assert r.status_code == 200
    datos = r.json()
    assert datos["version"] == esperado
    assert datos["environment"] == "test"
    assert "commit" in datos and "uptime_s" in datos


def test_metrics_expone_formato_prometheus(cliente):
    cliente.get("/health")
    r = cliente.get("/metrics")
    assert r.status_code == 200
    texto = r.text
    assert "http_requests_total" in texto
    assert "http_request_duration_seconds_bucket" in texto
    assert "orbita_api_info" in texto


def test_cada_respuesta_lleva_request_id(cliente):
    r = cliente.get("/health", headers={"X-Request-ID": "prueba-123"})
    assert r.headers["X-Request-ID"] == "prueba-123"


def test_ruta_inexistente_da_404(cliente):
    assert cliente.get("/no-existe").status_code == 404
