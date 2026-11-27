from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.settings import settings


def test_large_request_is_rejected_with_cors_and_request_id(monkeypatch):
    monkeypatch.setattr(settings, "max_request_bytes", 80)
    client = TestClient(create_app())
    response = client.post("/api/v1/skills/extract", json={"text": "Python " * 30}, headers={
        "Origin": "https://example.com",
    })
    assert response.status_code == 413
    assert response.headers["access-control-allow-origin"] == "*"
    assert response.json()["correlation_id"] == response.headers["X-Request-ID"]
