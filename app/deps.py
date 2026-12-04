from functools import lru_cache

from app.config import get_settings
from app.database import get_collection
from app.repository import HitRepository
from app.service import MetricsService


@lru_cache
def get_service() -> MetricsService:
    settings = get_settings()
    return MetricsService(HitRepository(get_collection(settings)), settings.ip_hash_salt, settings.rate_limit_per_minute)
