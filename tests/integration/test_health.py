import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.core.security import load_or_create_token


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("BROWSEWISE_DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    from app.main import create_app
    yield TestClient(create_app(), base_url="http://127.0.0.1")
    get_settings.cache_clear()


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_auth_required(client, tmp_path):
    assert client.get("/api/health/auth").status_code == 401
    headers = {"X-API-Token": load_or_create_token(tmp_path)}
    assert client.get("/api/health/auth", headers=headers).status_code == 200


def test_foreign_host_rejected(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400
