# API de métricas

Cuenta las visitas de los blogs. FastAPI + GraphQL (Strawberry) + MongoDB, sin cookies y sin guardar IPs.

## Correr en local (sin instalar MongoDB)
```bash
python -m venv .venv && source .venv/Scripts/activate   # Git Bash en Windows
pip install -r requirements.txt
cp .env.example .env            # STORAGE=memory: los datos se pierden al reiniciar
uvicorn app.main:app --port 8002
```
Con MongoDB real (por ejemplo `docker run -d -p 27017:27017 mongo:7`): en `.env` pon `STORAGE=mongo`.

## Cómo funciona
1. El Builder pone en el blog `<script defer src="{METRICS_PUBLIC_URL}/beacon.js" data-blog="ID">`.
2. El script manda `POST /collect` (ruta + referrer). El servidor guarda un código anónimo (hash con sal de IP+navegador), nunca la IP. Ignora bots, respeta “No rastrear” y limita visitas por minuto.
3. El CMS consulta `POST /graphql` (con `X-API-Key`):
```graphql
query { metricas(blogId: 1, dias: 30) { visitas visitantesUnicos porDia { fecha visitas } topArticulos { ruta visitas } referidores { origen visitas } } }
```
La consulta de la propuesta (`metricas(blogId: 1) { visitas visitantesUnicos }`) sigue funcionando. Los días son UTC.

Pruebas: `python -m pytest -q`. Documentación interactiva: http://localhost:8002/graphql
