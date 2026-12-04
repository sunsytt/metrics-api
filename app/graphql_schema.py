"""Esquema GraphQL. La consulta de la propuesta del maestro sigue funcionando tal cual:

    query { metricas(blogId: 1) { visitas visitantesUnicos } }
"""
import hmac
import typing

import strawberry
from strawberry.permission import BasePermission
from strawberry.types import Info

from app.config import get_settings
from app.deps import get_service


class HasApiKey(BasePermission):
    message = "Clave de API inválida"

    def has_permission(self, source: typing.Any, info: Info, **kwargs) -> bool:
        expected = get_settings().api_key
        if not expected:
            return True
        given = info.context["request"].headers.get("x-api-key", "")
        return hmac.compare_digest(given, expected)


@strawberry.type
class DiaMetricas:
    fecha: str
    visitas: int
    visitantes_unicos: int


@strawberry.type
class Pagina:
    ruta: str
    visitas: int
    visitantes_unicos: int


@strawberry.type
class Referidor:
    origen: str
    visitas: int


@strawberry.type
class Metricas:
    blog_id: int
    dias: int
    visitas: int
    visitantes_unicos: int
    por_dia: list[DiaMetricas]
    top_articulos: list[Pagina]
    referidores: list[Referidor]


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[HasApiKey])
    def metricas(self, blog_id: int, dias: int = 30) -> Metricas:
        r = get_service().report(blog_id, dias)
        return Metricas(
            blog_id=blog_id,
            dias=r["days"],
            visitas=r["visits"],
            visitantes_unicos=r["unique"],
            por_dia=[DiaMetricas(fecha=d["day"], visitas=d["visits"], visitantes_unicos=d["unique"]) for d in r["per_day"]],
            top_articulos=[Pagina(ruta=p["path"], visitas=p["visits"], visitantes_unicos=p["unique"]) for p in r["top_pages"]],
            referidores=[Referidor(origen=x["host"], visitas=x["visits"]) for x in r["referrers"]],
        )


schema = strawberry.Schema(query=Query)
