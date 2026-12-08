# Contrato de la API (v1)

Base: `https://<servicio>.up.railway.app`. Respuestas en JSON. Las rutas de negocio llevan el
prefijo `/api/v1` para poder cambiar el contrato sin romper la app.

## Misiones

`GET /api/v1/misiones?grado=1`

```json
{
  "total": 3,
  "misiones": [
    {"id": "m-01", "titulo": "Sumas con apoyo visual", "planeta": "Luna",
     "materia": "matematicas", "grado": 1, "preguntas": 5, "estrellas_max": 3}
  ]
}
```

`GET /api/v1/misiones/{mision_id}` → la misión, o `404`.

## Registrar un intento

`POST /api/v1/misiones/{mision_id}/intentos` · cabecera `X-API-Key: <clave>`

```json
{"intento_id": "0b8c…", "estudiante_id": "luna.astro", "aciertos": 4, "total": 5}
```

| Respuesta | Cuándo |
|---|---|
| `201` | Intento nuevo registrado. Devuelve `porcentaje`, `estrellas` y `registrado_en`. |
| `200` | El mismo `intento_id` ya existía (reenvío desde el teléfono): no se duplica. |
| `401` | Falta la clave o es incorrecta. |
| `404` | La misión o el estudiante no existen. |
| `422` | Datos inválidos (`aciertos` mayor que `total`, `total` ≤ 0, campos faltantes). |

Estrellas: 3 con 90 % o más, 2 con 70 %, 1 con 40 %, 0 debajo.

## Progreso del estudiante

`GET /api/v1/estudiantes/{estudiante_id}/progreso`

```json
{
  "estudiante": {"id": "luna.astro", "nombre": "Luna", "grado": 1, "grupo": "ORB-2A7K"},
  "estudiante_id": "luna.astro",
  "intentos": 2,
  "misiones_completadas": 1,
  "misiones_totales": 5,
  "estrellas": 3,
  "estrellas_por_mision": {"m-01": 3}
}
```

Estudiantes de demostración: `luna.astro`, `teo.cosmos`.

> Los intentos viven en memoria: se pierden cuando el servicio se reinicia o se vuelve a desplegar.
