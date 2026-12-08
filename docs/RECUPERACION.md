# Procedimiento de despliegue, recuperación y reversión

## 1. Volver a desplegar la aplicación desde cero

Si el servicio de Render se borra o hay que montarlo en otra cuenta:

1. Render → *New* → *Blueprint* → seleccionar `ObedGuzmanGuz/orbita-kids-api` → *Apply*.
   `render.yaml` recrea el servicio con el mismo plan, Dockerfile, `/health` y variables.
2. Copiar el nuevo *Deploy Hook* (Settings) y actualizar el secreto `RENDER_DEPLOY_HOOK_URL` en GitHub.
3. Si la URL cambió, actualizar la variable `API_URL` en GitHub y `monitoreo/prometheus/objetivos.yml`.
4. GitHub → *Actions* → *CI/CD · liberación y despliegue* → *Run workflow* (rama `main`).
5. Confirmar que el job 3 termina en verde y que `GET /version` muestra el commit esperado.

Tiempo estimado: 10 a 15 minutos.

## 2. El despliegue nuevo falla

| Síntoma | Qué pasa | Qué hacer |
|---|---|---|
| Falla el job 1 o 2 del pipeline | La versión no se despliega; producción no cambia. | Revisar el resumen del job y los reportes; corregir y volver a subir. |
| Render no puede construir la imagen | Render marca el despliegue como fallido y mantiene la versión anterior. | Render → *Events* / *Logs* del despliegue; corregir el Dockerfile o las dependencias. |
| La versión nueva no pasa `/health` | Render cancela el despliegue y la anterior sigue en servicio. | Revisar *Logs*; corregir; o hacer la reversión del punto 3. |
| `verify_deploy.py` agota el tiempo | La versión nueva no quedó en línea en 15 minutos. | Revisar Render. Si producción quedó dañada, aplicar el punto 3. |
| Las pruebas de humo públicas fallan | La versión está en línea pero responde mal. | **Reversión inmediata** (punto 3) y luego investigar. |

## 3. Reversión a la última versión estable

Opción A — desde GitHub (recomendada):

1. *Actions* → *Reversión (rollback)* → *Run workflow*.
2. Escribir el tag estable anterior (por ejemplo `v1.0.0`) → *Run*.
3. El workflow despliega ese commit en Render y verifica `/version` y las pruebas de humo.

Opción B — desde la terminal:

```bash
export RENDER_DEPLOY_HOOK_URL='...'   # no lo guardes en archivos
export API_URL=https://orbita-kids-api.onrender.com
./scripts/rollback.sh v1.0.0
```

Opción C — desde Render: servicio → *Events* → despliegue anterior → *Rollback*.

Después de revertir, corregir el error en una versión nueva (`vX.Y.Z+1`); no se mueve ni se borra
el tag que falló, para conservar el historial.

## 4. El servicio está caído sin que haya habido despliegue

1. Abrir `https://<servicio>.onrender.com/health`. En el plan gratuito, la primera petición tras
   15 minutos sin tráfico puede tardar cerca de un minuto (arranque en frío); esperar y reintentar.
2. Revisar Render → *Logs* y *Events* (reinicios, falta de memoria).
3. Reiniciar: Render → *Manual Deploy* → *Restart service*, o volver a ejecutar el pipeline.
4. Si persiste, revertir a la última versión estable (punto 3).

## 5. Rotar la clave de la API

1. Render → servicio → *Environment* → `API_KEY` → *Generate* (o escribir una nueva) → *Save*.
2. Render reinicia el servicio con la nueva clave. Entregar la clave solo a quien la necesite.
