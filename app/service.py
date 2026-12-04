"""Reglas de negocio: anonimizar, filtrar bots, validar y armar los reportes."""
import hashlib
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

from app.repository import HitRepository

BOT_PATTERN = re.compile(r"bot|crawl|spider|slurp|headless|preview|lighthouse|monitor|curl|python-requests", re.I)
MAX_DAYS = 365


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class MetricsService:
    def __init__(self, repo: HitRepository, salt: str, rate_limit: int):
        self.repo = repo
        self.salt = salt
        self.rate_limit = rate_limit

    # --------------------------------------------------------------- ingesta
    def visitor_id(self, ip: str, user_agent: str) -> str:
        """Hash con sal: sirve para contar visitantes únicos sin guardar la IP ni el navegador."""
        return hashlib.sha256(f"{self.salt}|{ip}|{user_agent}".encode()).hexdigest()[:32]

    @staticmethod
    def clean_path(path: str) -> str | None:
        path = (path or "").split("?")[0].split("#")[0].strip()
        if not path.startswith("/") or len(path) > 200:
            return None
        if len(path) > 1:
            path = path.rstrip("/")
        return path

    @staticmethod
    def referrer_host(referrer: str | None, own_host: str | None = None) -> str | None:
        if not referrer:
            return None
        host = (urlparse(referrer).hostname or "").lower()
        if not host or host == (own_host or "").lower():
            return None  # navegación interna: no es una fuente de tráfico
        return host[:100]

    def record(self, *, blog_id: int, path: str, referrer: str | None, ip: str, user_agent: str,
               own_host: str | None = None, now: datetime | None = None) -> bool:
        """Guarda una visita. Devuelve False si se ignoró (bot, ruta inválida o demasiadas visitas seguidas)."""
        now = now or utcnow()
        clean = self.clean_path(path)
        if clean is None or blog_id < 1 or BOT_PATTERN.search(user_agent or ""):
            return False
        visitor = self.visitor_id(ip, user_agent)
        if self.repo.recent_count(visitor, now - timedelta(minutes=1)) >= self.rate_limit:
            return False
        self.repo.add(blog_id=blog_id, path=clean, visitor=visitor,
                      referrer=self.referrer_host(referrer, own_host), ts=now)
        return True

    # --------------------------------------------------------------- consulta
    def report(self, blog_id: int, days: int = 30, now: datetime | None = None) -> dict:
        days = max(1, min(days, MAX_DAYS))
        today = (now or utcnow()).date()
        first = today - timedelta(days=days - 1)
        first_day = first.isoformat()

        visits, unique = self.repo.totals(blog_id, first_day)
        found = {r["day"]: r for r in self.repo.by_day(blog_id, first_day)}
        per_day = []
        for i in range(days):  # rellena con ceros los días sin visitas
            d = (first + timedelta(days=i)).isoformat()
            row = found.get(d, {})
            per_day.append({"day": d, "visits": row.get("visits", 0), "unique": row.get("unique", 0)})
        return {
            "visits": visits,
            "unique": unique,
            "days": days,
            "per_day": per_day,
            "top_pages": self.repo.top_paths(blog_id, first_day, 10),
            "referrers": self.repo.top_referrers(blog_id, first_day, 10),
        }
