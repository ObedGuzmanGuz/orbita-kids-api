"""Configuración de la API leída de variables de entorno.

Ningún secreto vive en el código: todo llega por variables de entorno
(en Railway, desde la pestaña Variables del servicio; en local, desde .env).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def _leer_version() -> str:
    """Versión del software: APP_VERSION o, si no existe, el archivo VERSION."""
    desde_entorno = os.getenv("APP_VERSION", "").strip()
    if desde_entorno:
        return desde_entorno
    try:
        return (RAIZ / "VERSION").read_text(encoding="utf-8").strip()
    except OSError:
        return "0.0.0-dev"


def _leer_commit() -> str:
    """Commit desplegado.

    Orden: GIT_COMMIT (imagen construida por el pipeline), el archivo COMMIT que
    el pipeline escribe antes de subir el código con `railway up`, o
    RAILWAY_GIT_COMMIT_SHA (despliegue hecho por Railway desde GitHub).
    """
    valor = os.getenv("GIT_COMMIT", "").strip()
    if valor:
        return valor
    try:
        valor = (RAIZ / "COMMIT").read_text(encoding="utf-8").strip()
    except OSError:
        valor = ""
    return valor or os.getenv("RAILWAY_GIT_COMMIT_SHA", "").strip() or "local"


def _lista(valor: str) -> list[str]:
    return [parte.strip() for parte in valor.split(",") if parte.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = "orbita-kids-api"
    version: str = field(default_factory=_leer_version)
    commit: str = field(default_factory=_leer_commit)
    environment: str = field(default_factory=lambda: os.getenv("APP_ENV", "local"))
    log_level: str = field(default_factory=lambda: os.getenv("LOG_LEVEL", "INFO").upper())
    api_key: str = field(default_factory=lambda: os.getenv("API_KEY", ""))
    # Si se define, GET /metrics exige este token (Bearer o contraseña de Basic auth).
    metrics_token: str = field(default_factory=lambda: os.getenv("METRICS_TOKEN", ""))
    cors_origins: list[str] = field(default_factory=lambda: _lista(os.getenv("CORS_ORIGINS", "*")))


def get_settings() -> Settings:
    return Settings()
