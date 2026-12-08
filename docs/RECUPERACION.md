# Procedimiento de despliegue, recuperación y reversión

## 1. Volver a desplegar la aplicación desde cero

Si el servicio de Railway se borra o hay que montarlo en otra cuenta:

1. Railway → *New Project* → *Empty Project* → *Create* → *Empty Service* llamado `orbita-kids-api`.
2. En el servicio: *Variables* `API_KEY` = `${{secret(32)}}` y `PORT` = `8000`;
   *Settings* → *Healthcheck Path* = `/health`; *Networking* → *Generate Domain* (puerto 8000).
3. Proyecto → *Settings* → *Tokens* → nuevo token de proyecto; guardarlo en el secreto
   `RAILWAY_TOKEN` de GitHub.
4. Si la URL cambió, actualizar la variable `API_URL` en GitHub y `monitoreo/prometheus/objetivos.yml`.
5. GitHub → *Actions* → *CI/CD · liberación y despliegue* → *Run workflow* (rama `main`).
6. Confirmar que el job 3 termina en verde y que `GET /version` muestra el commit esperado.

Tiempo estimado: 10 a 15 minutos.

## 2. El despliegue nuevo falla

| Síntoma | Qué pasa | Qué hacer |
|---|---|---|
| Falla el job 1 o 2 del pipeline | La versión no se despliega; producción no cambia. | Revisar el resumen del job y los reportes; corregir y volver a subir. |
| `railway up` falla (build en Railway) | Railway marca el despliegue como fallido y mantiene la versión anterior. | Revisar los *Build Logs* del despliegue en Railway; corregir el Dockerfile o las dependencias. |
| La versión nueva no pasa `/health` | Railway no le pasa tráfico; la anterior sigue en servicio. | Revisar *Deploy Logs*; corregir; o hacer la reversión del punto 3. |
| `verify_deploy.py` agota el tiempo | La versión nueva no quedó en línea en 15 minutos. | Revisar Railway. Si producción quedó dañada, aplicar el punto 3. |
| Las pruebas de humo públicas fallan | La versión está en línea pero responde mal. | **Reversión inmediata** (punto 3) y luego investigar. |

## 3. Reversión a la última versión estable

Opción A — desde GitHub (recomendada):

1. *Actions* → *Reversión (rollback)* → *Run workflow*.
2. Escribir el tag estable anterior (por ejemplo `v1.0.0`) → *Run*.
3. El workflow vuelve a desplegar el código de ese tag en Railway y verifica `/version` y las
   pruebas de humo.

Opción B — desde la terminal:

```bash
export RAILWAY_TOKEN='...'   # no lo guardes en archivos
export API_URL=https://orbita-kids-api-production.up.railway.app
./scripts/rollback.sh v1.0.0
```

Opción C — desde Railway: servicio → *Deployments* → despliegue anterior → menú → *Redeploy*
(o *Rollback*).

Después de revertir, corregir el error en una versión nueva (`vX.Y.Z+1`); no se mueve ni se borra
el tag que falló, para conservar el historial.

## 4. El servicio está caído sin que haya habido despliegue

1. Abrir `https://<servicio>.up.railway.app/health`. En el plan gratuito el servicio puede estar
   dormido; la primera petición lo despierta y tarda unos segundos.
2. Revisar Railway → *Deployments* → *View logs* y *Observability* (reinicios, memoria).
3. Reiniciar: Railway → despliegue activo → *Restart*, o volver a ejecutar el pipeline.
4. Si persiste, revertir a la última versión estable (punto 3).
5. Si se agotó el crédito mensual del plan gratuito, Railway detiene el servicio hasta el
   siguiente ciclo: revisar *Usage* en la cuenta.

## 5. Rotar la clave de la API

1. Railway → servicio → *Variables* → `API_KEY` → cambiar el valor (o `${{secret(32)}}` otra vez).
2. Railway vuelve a desplegar con la nueva clave. Entregar la clave solo a quien la necesite.

## Miembros del equipo:
  Obed Guzmán Flores
  Yazmin Gutierrez Hernandez
  Citlalli Perez Dionicio
  Jennifer Bautista Barrios
  Michelle Castro Otero

