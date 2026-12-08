# Imagen de la API de demostración de Órbita Kids.
# Etapa 1 (build): instala dependencias en un entorno virtual.
# Etapa 2 (runtime): copia solo lo necesario y corre con un usuario sin privilegios.

FROM python:3.12-slim AS build
WORKDIR /build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
COPY requirements.txt .
RUN python -m venv /venv && /venv/bin/pip install -r requirements.txt

FROM python:3.12-slim AS runtime

# Datos de la versión: el pipeline los pasa con --build-arg.
# En Railway quedan vacíos y la app lee el archivo COMMIT que escribe el pipeline.
ARG GIT_COMMIT=""
ARG BUILD_DATE=""
LABEL org.opencontainers.image.title="orbita-kids-api" \
      org.opencontainers.image.description="API de demostración de Órbita Kids" \
      org.opencontainers.image.source="https://github.com/ObedGuzmanGuz/orbita-kids-api" \
      org.opencontainers.image.revision="${GIT_COMMIT}" \
      org.opencontainers.image.created="${BUILD_DATE}"

ENV PATH="/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GIT_COMMIT="${GIT_COMMIT}" \
    APP_ENV=production \
    PORT=8000

RUN useradd --create-home --uid 10001 orbita
WORKDIR /app
COPY --from=build /venv /venv
# COMMI[T] copia el archivo COMMIT solo si existe (lo crea el pipeline).
COPY VERSION COMMI[T] ./
COPY app ./app
USER orbita

EXPOSE 8000

# Docker revisa la salud del contenedor con el mismo endpoint que Railway.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health', timeout=4)" || exit 1

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips='*'"]
