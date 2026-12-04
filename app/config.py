from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    storage: str = "memory"  # "memory" | "mongo"
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "metrics"
    api_key: str = ""
    ip_hash_salt: str = "dev-salt"
    collect_origins: str = "*"
    rate_limit_per_minute: int = 60  # visitas por visitante por minuto (anti-abuso básico)

    @property
    def collect_origins_list(self) -> list[str]:
        return [o.strip() for o in self.collect_origins.split(",") if o.strip()] or ["*"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
