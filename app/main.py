"""API del backend de Órbita Kids.

Rutas operativas (para el despliegue y el monitoreo):
  GET /health   salud básica (Railway la usa para aprobar cada despliegue)
  GET /ready    lista para recibir tráfico (datos cargados, configuración válida)
  GET /version  versión y commit desplegados (el pipeline la usa para verificar)
  GET /metrics  métricas en formato Prometheus (protegidas con METRICS_TOKEN si existe)

Rutas de negocio (contrato de la app móvil, prefijo /api/v1):
  GET  /api/v1/misiones
  GET  /api/v1/misiones/{mision_id}
  POST /api/v1/misiones/{mision_id}/intentos      (requiere X-API-Key)
  GET  /api/v1/estudiantes/{estudiante_id}/progreso
"""

from __future__ import annotations

import base64
import binascii
import hmac
import time
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field, model_validator
from starlette.responses import Response

from app.config import Settings, get_settings
from app.data import Almacen
from app.observabilidad import (
    INFO,
    INICIO,
    INTENTOS,
    MiddlewareObservabilidad,
    configurar_logs,
)

settings: Settings = get_settings()
logger = configurar_logs(settings.log_level)
almacen = Almacen()
ARRANQUE = time.time()


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    INFO.labels(settings.version, settings.commit[:12], settings.environment).set(1)
    INICIO.set(ARRANQUE)
    logger.info(
        "api iniciada",
        extra={
            "datos": {
                "version": settings.version,
                "commit": settings.commit,
                "environment": settings.environment,
                "api_key_configurada": bool(settings.api_key),
                "metrics_protegidas": bool(settings.metrics_token),
            }
        },
    )
    yield
    logger.info("api detenida")


app = FastAPI(
    title="Órbita Kids · API",
    version=settings.version,
    description=(
        "API del backend de la app móvil de Órbita Kids: catálogo de misiones, "
        "registro de intentos y progreso de los estudiantes."
    ),
    lifespan=ciclo_de_vida,
)
app.add_middleware(MiddlewareObservabilidad, logger=logger)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ------------------------------------------------------------------ modelos
class IntentoEntrada(BaseModel):
    intento_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="ID único generado por el teléfono; reenviarlo no duplica el intento.",
        min_length=1,
        max_length=64,
    )
    estudiante_id: str = Field(min_length=1, max_length=64)
    aciertos: int = Field(ge=0)
    total: int = Field(gt=0, le=50)

    @model_validator(mode="after")
    def aciertos_no_mayores_que_total(self) -> IntentoEntrada:
        if self.aciertos > self.total:
            raise ValueError("aciertos no puede ser mayor que total")
        return self


def exigir_api_key(x_api_key: str | None = Header(default=None)) -> None:
    """Las escrituras requieren la clave de la API (variable API_KEY)."""
    if not settings.api_key:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "API_KEY no configurada en el servidor"
        )
    if not x_api_key or not hmac.compare_digest(x_api_key, settings.api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "X-API-Key inválida o ausente")


def _token_de_metricas(authorization: str | None) -> str:
    """Extrae el token de `Bearer <token>` o la contraseña de `Basic <usuario:token>`."""
    if not authorization:
        return ""
    esquema, _, valor = authorization.partition(" ")
    if esquema.lower() == "bearer":
        return valor.strip()
    if esquema.lower() == "basic":
        try:
            decodificado = base64.b64decode(valor.strip(), validate=True).decode()
        except (binascii.Error, UnicodeDecodeError):
            return ""
        return decodificado.partition(":")[2]
    return ""


def exigir_token_metricas(authorization: str | None = Header(default=None)) -> None:
    """Grafana Cloud solo lee métricas de URLs protegidas: si METRICS_TOKEN existe,
    /metrics lo exige. Sin la variable (en local) queda abierto."""
    if not settings.metrics_token:
        return
    recibido = _token_de_metricas(authorization)
    if not recibido or not hmac.compare_digest(recibido, settings.metrics_token):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Token de métricas inválido o ausente",
            headers={"WWW-Authenticate": 'Bearer realm="metrics"'},
        )


# --------------------------------------------------------- rutas operativas
@app.get("/", tags=["operacion"])
def raiz() -> dict:
    return {
        "servicio": settings.app_name,
        "version": settings.version,
        "documentacion": "/docs",
        "salud": "/health",
    }


@app.get("/health", tags=["operacion"])
def health() -> dict:
    return {"status": "ok"}


@app.get("/ready", tags=["operacion"])
def ready() -> JSONResponse:
    checks = {
        "datos_cargados": len(almacen.misiones()) > 0,
        "api_key_configurada": bool(settings.api_key),
    }
    listo = all(checks.values())
    return JSONResponse(
        status_code=200 if listo else 503,
        content={"status": "ready" if listo else "not_ready", "checks": checks},
    )


@app.get("/version", tags=["operacion"])
def version() -> dict:
    return {
        "version": settings.version,
        "commit": settings.commit,
        "environment": settings.environment,
        "iniciado_en": datetime.fromtimestamp(ARRANQUE, tz=UTC).isoformat(),
        "uptime_s": round(time.time() - ARRANQUE, 1),
    }


@app.get(
    "/metrics",
    tags=["operacion"],
    include_in_schema=False,
    dependencies=[Depends(exigir_token_metricas)],
)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ------------------------------------------------------- rutas de negocio
@app.get("/api/v1/misiones", tags=["misiones"])
def listar_misiones(request: Request) -> dict:
    misiones = almacen.misiones()
    grado = request.query_params.get("grado")
    if grado and grado.isdigit():
        misiones = [m for m in misiones if m["grado"] == int(grado)]
    return {"total": len(misiones), "misiones": misiones}


@app.get("/api/v1/misiones/{mision_id}", tags=["misiones"])
def obtener_mision(mision_id: str) -> dict:
    mision = almacen.mision(mision_id)
    if mision is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Misión no encontrada")
    return mision


@app.post(
    "/api/v1/misiones/{mision_id}/intentos",
    tags=["misiones"],
    dependencies=[Depends(exigir_api_key)],
)
def registrar_intento(mision_id: str, entrada: IntentoEntrada) -> JSONResponse:
    if almacen.mision(mision_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Misión no encontrada")
    if almacen.estudiante(entrada.estudiante_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado")
    intento, creado = almacen.registrar_intento(
        mision_id, entrada.intento_id, entrada.estudiante_id, entrada.aciertos, entrada.total
    )
    if creado:
        INTENTOS.labels(mision_id).inc()
    return JSONResponse(status_code=201 if creado else 200, content=intento)


@app.get("/api/v1/estudiantes/{estudiante_id}/progreso", tags=["estudiantes"])
def progreso(estudiante_id: str) -> dict:
    estudiante = almacen.estudiante(estudiante_id)
    if estudiante is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Estudiante no encontrado")
    return {"estudiante": estudiante, **almacen.progreso(estudiante_id)}
