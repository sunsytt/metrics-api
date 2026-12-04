import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.deps import get_service
from app.main import app


@pytest.fixture()
def client():
    get_service.cache_clear()  # base de datos en memoria limpia en cada prueba
    settings = get_settings()
    settings.api_key = ""
    with TestClient(app) as c:
        yield c
    get_service.cache_clear()
