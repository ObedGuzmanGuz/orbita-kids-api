"""Registros (logs) en JSON y métricas para Prometheus."""

from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from datetime import UTC, datetime

from prometheus_client import Counter, Gauge, Histogram
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

# ---------------------------------------------------------------- métricas
PETICIONES = Counter(
    "http_requests_total",
    "Peticiones HTTP atendidas",
    ["method", "path", "status"],
)
DURACION = Histogram(
    "http_request_duration_seconds",
    "Tiempo de respuesta de las peticiones HTTP",
    ["method", "path"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0),
)
EN_CURSO = Gauge("http_requests_in_progress", "Peticiones en curso")
INFO = Gauge(
    "orbita_api_info",
    "Versión desplegada (valor siempre 1)",
    ["version", "commit", "environment"],
)
INTENTOS = Counter(
    "orbita_intentos_registrados_total",
    "Intentos de misión registrados",
    ["mision_id"],
)
INICIO = Gauge("orbita_api_start_time_seconds", "Momento de arranque del proceso")

# Rutas que no se cuentan en las métricas de tráfico (sondas y scraping).
RUTAS_INTERNAS = {"/metrics"}


# ---------------------------------------------------------------- logs JSON
class FormatoJSON(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        datos = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        extra = getattr(record, "datos", None)
        if isinstance(extra, dict):
            datos.update(extra)
        if record.exc_info:
            datos["exc"] = self.formatException(record.exc_info)
        return json.dumps(datos, ensure_ascii=False)


def configurar_logs(nivel: str) -> logging.Logger:
    manejador = logging.StreamHandler(sys.stdout)
    manejador.setFormatter(FormatoJSON())
    raiz = logging.getLogger()
    raiz.handlers = [manejador]
    raiz.setLevel(nivel)
    # uvicorn ya tiene su propio log de accesos; usamos el nuestro en JSON.
    logging.getLogger("uvicorn.access").disabled = True
    return logging.getLogger("orbita")


def _plantilla_ruta(request: Request) -> str:
    """Usa la plantilla de la ruta (/misiones/{mision_id}) para no crear una
    serie de métricas por cada id distinto."""
    ruta = request.scope.get("route")
    plantilla = getattr(ruta, "path", None)
    return plantilla or "sin_ruta"


class MiddlewareObservabilidad(BaseHTTPMiddleware):
    def __init__(self, app, logger: logging.Logger) -> None:
        super().__init__(app)
        self.logger = logger

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:16]
        inicio = time.perf_counter()
        EN_CURSO.inc()
        status = 500
        try:
            respuesta = await call_next(request)
            status = respuesta.status_code
        except Exception:
            self.logger.exception(
                "error no controlado",
                extra={"datos": {"request_id": request_id, "path": request.url.path}},
            )
            raise
        finally:
            EN_CURSO.dec()
            duracion = time.perf_counter() - inicio
            ruta = _plantilla_ruta(request)
            if request.url.path not in RUTAS_INTERNAS:
                PETICIONES.labels(request.method, ruta, str(status)).inc()
                DURACION.labels(request.method, ruta).observe(duracion)
                self.logger.info(
                    "peticion",
                    extra={
                        "datos": {
                            "request_id": request_id,
                            "method": request.method,
                            "path": request.url.path,
                            "route": ruta,
                            "status": status,
                            "duration_ms": round(duracion * 1000, 2),
                            "client": request.client.host if request.client else None,
                        }
                    },
                )
        respuesta.headers["X-Request-ID"] = request_id
        return respuesta
