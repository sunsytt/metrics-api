import json

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from strawberry.fastapi import GraphQLRouter

from app.config import get_settings
from app.deps import get_service
from app.graphql_schema import schema

app = FastAPI(title="API de métricas", version="0.1.0")

# /collect lo llaman los navegadores de los visitantes desde los blogs: debe aceptar sus dominios.
# /graphql lo llama solo el CMS (servidor a servidor) con X-API-Key; CORS no le afecta.
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().collect_origins_list,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["*"],
)

BEACON_JS = """(function () {
  var s = document.currentScript;
  if (!s || navigator.doNotTrack === "1") return;
  var blog = parseInt(s.getAttribute("data-blog"), 10);
  if (!blog) return;
  var url = new URL(s.src).origin + "/collect";
  var body = JSON.stringify({ blogId: blog, path: location.pathname, referrer: document.referrer });
  if (navigator.sendBeacon) { navigator.sendBeacon(url, body); }
  else { fetch(url, { method: "POST", body: body, keepalive: true, mode: "no-cors" }); }
})();
"""


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else ""


@app.get("/beacon.js", tags=["Recolección"])
def beacon() -> Response:
    """Script que se pega en el blog: <script defer src=".../beacon.js" data-blog="1"></script>"""
    return Response(BEACON_JS, media_type="application/javascript", headers={"Cache-Control": "public, max-age=3600"})


@app.post("/collect", status_code=204, tags=["Recolección"])
async def collect(request: Request) -> Response:
    """Recibe una visita. Siempre responde 204: al visitante nunca se le avisa si se ignoró."""
    try:
        data = json.loads((await request.body()) or b"{}")
        blog_id = int(data.get("blogId"))
        path = str(data.get("path", ""))
        referrer = data.get("referrer") or None
    except (ValueError, TypeError, AttributeError):
        return Response(status_code=204)
    origin = request.headers.get("origin", "")
    own_host = origin.split("://", 1)[-1].split("/")[0].split(":")[0] if origin else None
    get_service().record(
        blog_id=blog_id, path=path, referrer=referrer,
        ip=client_ip(request), user_agent=request.headers.get("user-agent", ""), own_host=own_host,
    )
    return Response(status_code=204)


async def get_context(request: Request) -> dict:
    return {"request": request}


app.include_router(GraphQLRouter(schema, context_getter=get_context), prefix="/graphql", tags=["GraphQL"])


@app.get("/health", tags=["Sistema"])
def health():
    return {"status": "ok"}
