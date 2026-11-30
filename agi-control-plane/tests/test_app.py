import os
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health_is_public_and_non_sensitive():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_readiness_reports_missing_secret_without_leaking_it(monkeypatch):
    monkeypatch.delenv("STUDIO_API_TOKEN", raising=False)
    response = client.get("/readyz")
    assert response.status_code == 200
    assert response.json()["status"] == "configuration_required"
    assert "STUDIO_API_TOKEN" not in response.text

def test_private_status_fails_closed_without_secret(monkeypatch):
    monkeypatch.delenv("STUDIO_API_TOKEN", raising=False)
    response = client.get("/v1/status")
    assert response.status_code == 503

def test_private_status_requires_bearer_token(monkeypatch):
    monkeypatch.setenv("STUDIO_API_TOKEN", "test-only-secret")
    assert client.get("/v1/status").status_code == 401
    response = client.get("/v1/status", headers={"Authorization": "Bearer test-only-secret"})
    assert response.status_code == 200
    assert response.json()["agent_execution_enabled"] is False
