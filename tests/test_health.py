from fastapi.testclient import TestClient
import pytest
import psycopg
from backend import main

@pytest.mark.parametrize("ok", [True, False])
def test_status(monkeypatch, ok):
    monkeypatch.setattr(main, "check_database", lambda: ok)
    response = TestClient(main.app,base_url="http://127.0.0.1:8001").get("/api/health")
    assert response.status_code == (200 if ok else 503)
    assert response.json()["database"] == ("online" if ok else "unavailable")
    assert response.headers["cache-control"] == "no-store"

def test_outage(monkeypatch):
    def failed():
        raise psycopg.OperationalError("private connection details")
    monkeypatch.setattr(main, "check_database", failed)
    response = TestClient(main.app,base_url="http://127.0.0.1:8001").get("/api/health")
    assert response.status_code == 503
    assert response.json()["api"] == "online"
    assert "private" not in response.text
