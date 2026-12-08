"""/metrics queda protegido cuando existe METRICS_TOKEN (requisito de Grafana Cloud)."""

import base64
from dataclasses import replace

import pytest

import app.main as main


@pytest.fixture()
def con_token(monkeypatch):
    monkeypatch.setattr(main, "settings", replace(main.settings, metrics_token="tok-123"))


def test_sin_token_configurado_metrics_es_abierto(cliente):
    assert cliente.get("/metrics").status_code == 200


def test_con_token_configurado_rechaza_sin_credenciales(cliente, con_token):
    r = cliente.get("/metrics")
    assert r.status_code == 401
    assert "Bearer" in r.headers["WWW-Authenticate"]


def test_con_token_acepta_bearer(cliente, con_token):
    r = cliente.get("/metrics", headers={"Authorization": "Bearer tok-123"})
    assert r.status_code == 200
    assert "http_requests_total" in r.text


def test_con_token_acepta_basic_auth(cliente, con_token):
    credenciales = base64.b64encode(b"grafana:tok-123").decode()
    r = cliente.get("/metrics", headers={"Authorization": f"Basic {credenciales}"})
    assert r.status_code == 200


@pytest.mark.parametrize("cabecera", ["Bearer otro", "Basic !!!", "Token tok-123"])
def test_con_token_rechaza_credenciales_incorrectas(cliente, con_token, cabecera):
    assert cliente.get("/metrics", headers={"Authorization": cabecera}).status_code == 401


def test_health_no_requiere_token(cliente, con_token):
    assert cliente.get("/health").status_code == 200
