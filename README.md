# metrics-api

API de métricas de visitas para los blogs publicados. Recibe eventos desde un script ligero (`beacon.js`) incrustado en el blog, los guarda en MongoDB y los expone al panel para mostrar gráficas.

## Stack

- Python + FastAPI
- MongoDB
- Docker

## Arquitectura

```
Blog en GitHub Pages ──▶ beacon.js ──▶ /collect ──▶ metrics-api ──▶ MongoDB
cms-front (panel) ──(METRICS_API_KEY)──▶ metrics-api (consultas)
```

- Escucha en el puerto **8002** detrás de Caddy (`metricas.tudominio.com`).
- El blog carga `https://TU_DOMINIO_METRICAS/beacon.js`.
- Solo acepta visitas de los orígenes listados en `COLLECT_ORIGINS`.
- Las IP no se guardan en claro: se procesan con `IP_HASH_SALT`.

## Variables de entorno

| Variable | Descripción |
|---|---|
| `METRICS_API_KEY` | Clave para consultar las métricas desde el panel |
| `IP_HASH_SALT` | Sal para anonimizar las IP de los visitantes |
| `COLLECT_ORIGINS` | Dominios de los blogs que pueden enviar visitas, separados por coma. Ej: `https://sunsytt.github.io` |

No cambies `IP_HASH_SALT` una vez que haya datos: se pierde la correlación de visitantes únicos.

## Integrar en un blog

Agrega al `<head>` del sitio publicado:

```html
<script defer src="https://TU_DOMINIO_METRICAS/beacon.js"></script>
```

Y agrega el dominio del blog a `COLLECT_ORIGINS`.

## Desarrollo local

```bash
python -m venv .venv
source .venv/Scripts/activate      # Git Bash en Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```

Comprobar: `http://localhost:8002/health`.

## Docker

El repo incluye `Dockerfile` y `.dockerignore`:

```bash
cd ~/app/deploy
docker compose up -d --build metrics
docker compose logs --tail 100 metrics
```

## Problemas frecuentes

- **No llegan visitas:** el dominio del blog no está en `COLLECT_ORIGINS`, o el blog no carga `beacon.js`.
- **Error de CORS en el navegador:** el origen del blog no coincide exactamente (revisa `http` vs `https` y la `/` final).
