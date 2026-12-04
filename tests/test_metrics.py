from datetime import datetime, timedelta

from app.config import get_settings
from app.deps import get_service

UA = "Mozilla/5.0 (X11; Linux) Chrome/130"
QUERY = """query($b:Int!,$d:Int){ metricas(blogId:$b, dias:$d){
  visitas visitantesUnicos dias
  porDia{ fecha visitas visitantesUnicos } topArticulos{ ruta visitas visitantesUnicos } referidores{ origen visitas } } }"""


def hit(client, path="/blog/a", blog=1, ua=UA, ip="1.1.1.1", ref="", origin="https://k.github.io"):
    return client.post(
        "/collect", content=f'{{"blogId":{blog},"path":"{path}","referrer":"{ref}"}}',
        headers={"user-agent": ua, "x-forwarded-for": ip, "origin": origin, "content-type": "text/plain"},
    )


def gql(client, blog=1, days=30, headers=None):
    r = client.post("/graphql", json={"query": QUERY, "variables": {"b": blog, "d": days}}, headers=headers or {})
    assert r.status_code == 200, r.text
    return r.json()


def test_beacon_is_served(client):
    r = client.get("/beacon.js")
    assert r.status_code == 200 and "sendBeacon" in r.text and "javascript" in r.headers["content-type"]


def test_collect_and_original_query_from_proposal(client):
    assert hit(client).status_code == 204
    hit(client)  # mismo visitante
    hit(client, ip="2.2.2.2")  # otro visitante
    r = client.post("/graphql", json={"query": "query { metricas(blogId: 1) { visitas visitantesUnicos } }"})
    assert r.json()["data"]["metricas"] == {"visitas": 3, "visitantesUnicos": 2}


def test_report_has_days_pages_and_referrers(client):
    hit(client, "/blog/a", ref="https://www.google.com/search?q=x")
    hit(client, "/blog/a/", ip="3.3.3.3", ref="https://k.github.io/blog")  # misma ruta (barra final) + interno
    hit(client, "/blog/b", ip="4.4.4.4")
    m = gql(client, days=7)["data"]["metricas"]
    assert m["dias"] == 7 and len(m["porDia"]) == 7
    assert m["porDia"][-1]["visitas"] == 3 and m["porDia"][0]["visitas"] == 0  # días sin datos = 0
    assert m["topArticulos"][0] == {"ruta": "/blog/a", "visitas": 2, "visitantesUnicos": 2}
    assert m["referidores"] == [{"origen": "www.google.com", "visitas": 1}]  # lo interno no cuenta


def test_blogs_are_isolated(client):
    hit(client, blog=1)
    hit(client, blog=2, ip="9.9.9.9")
    assert gql(client, blog=1)["data"]["metricas"]["visitas"] == 1
    assert gql(client, blog=3)["data"]["metricas"]["visitas"] == 0


def test_bots_bad_input_and_dnt_style_noise_are_ignored(client):
    assert hit(client, ua="Googlebot/2.1").status_code == 204
    assert hit(client, path="javascript:alert(1)").status_code == 204
    assert hit(client, path="/" + "x" * 300).status_code == 204
    assert client.post("/collect", content="no es json").status_code == 204
    assert client.post("/collect", content='{"blogId":"abc","path":"/"}').status_code == 204
    assert gql(client)["data"]["metricas"]["visitas"] == 0


def test_ip_is_never_stored(client):
    hit(client, ip="203.0.113.77")
    docs = list(get_service().repo.hits.find())
    assert len(docs) == 1 and "203.0.113.77" not in str(docs[0])
    assert len(docs[0]["visitor"]) == 32


def test_rate_limit_per_visitor(client):
    get_settings().rate_limit_per_minute = 3
    try:
        get_service.cache_clear()
        for _ in range(6):
            hit(client)
        assert gql(client)["data"]["metricas"]["visitas"] == 3
    finally:
        get_settings().rate_limit_per_minute = 60


def test_old_hits_fall_outside_window(client):
    svc = get_service()
    svc.record(blog_id=1, path="/viejo", referrer=None, ip="5.5.5.5", user_agent=UA,
               now=datetime.utcnow() - timedelta(days=40))
    hit(client, "/nuevo", ip="6.6.6.6")
    assert gql(client, days=30)["data"]["metricas"]["visitas"] == 1
    assert gql(client, days=90)["data"]["metricas"]["visitas"] == 2


def test_graphql_requires_api_key_when_configured(client):
    settings = get_settings()
    settings.api_key = "secreta"
    try:
        assert gql(client)["errors"][0]["message"] == "Clave de API inválida"
        ok = gql(client, headers={"X-API-Key": "secreta"})
        assert "errors" not in ok
        # /collect queda abierto: lo usan los visitantes
        assert hit(client).status_code == 204
    finally:
        settings.api_key = ""


def test_days_are_clamped(client):
    assert len(gql(client, days=100000)["data"]["metricas"]["porDia"]) == 365
    assert len(gql(client, days=0)["data"]["metricas"]["porDia"]) == 1
