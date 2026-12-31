import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from app.api.dependencies import get_service
from app.core.config import get_settings
from app.core.security import load_or_create_token


@pytest.fixture
def client(tmp_path, monkeypatch, model_dir):
    monkeypatch.setenv("BROWSEWISE_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("BROWSEWISE_MODEL_DIR", str(model_dir))
    monkeypatch.setenv("BROWSEWISE_LLM_PROVIDER", "none")
    get_settings.cache_clear()
    get_service.cache_clear()
    from app.main import create_app
    yield TestClient(create_app(), base_url="http://127.0.0.1",
                     headers={"X-API-Token": load_or_create_token(tmp_path)})
    get_settings.cache_clear()
    get_service.cache_clear()


def test_flow(client):
    assert client.get("/api/analytics/overview").status_code == 404
    assert client.post("/api/history/connect", json={"path": "x", "consent": False}).status_code == 403
    assert client.post("/api/history/sample").status_code == 201
    for path in ("analytics/overview", "analytics/websites", "ml/clusters", "ml/behaviour", "ml/sequence",
                 "ml/classifier", "insights/report", "goals", "progress", "goals/suggestions", "ai/history"):
        assert client.get(f"/api/{path}").status_code == 200, path
    assert client.post("/api/ai/chat", json={"question": "top sites"}).status_code == 200
    goal = {"category": "Entertainment", "direction": "at_most", "minutes_per_day": 30}
    assert client.post("/api/goals", json=goal).status_code == 201
    assert client.post("/api/goals", json={**goal, "minutes_per_day": -1}).status_code == 422
    report = client.get("/api/insights/report").json()
    pdf = client.post("/api/insights/pdf", json={"report": report["report"], "mode": report["mode"]})
    assert pdf.content.startswith(b"%PDF")
    assert client.delete("/api/history/data").status_code == 204
