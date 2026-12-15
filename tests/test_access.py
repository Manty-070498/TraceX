from fastapi.testclient import TestClient
from backend.main import app

def test_access(monkeypatch):
    monkeypatch.setattr("backend.access.password",lambda:"test-only")
    with TestClient(app,base_url="http://127.0.0.1:8001") as c:
        for path in ("/","/api/incidents","/api/events","/api/incidents/2/report.pdf","/openapi.json"):
            assert c.get(path).status_code==401
        assert c.post("/api/imports").status_code==401
        assert c.get("/",auth=("analyst","bad")).status_code==401
        assert c.get("/",headers={"host":"other.invalid"}).status_code==400
        assert c.post("/api/imports",headers={"origin":"https://example.com"}).status_code==403
        ok=c.get("/openapi.json",auth=("analyst","test-only"))
        assert ok.status_code==200 and ok.headers["cache-control"]=="no-store"
        assert ok.headers["x-frame-options"]=="DENY"
