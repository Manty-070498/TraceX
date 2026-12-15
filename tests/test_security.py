from pathlib import Path
from tests.test_ingest import client,send

ADMIN=("analyst","test-only")
def enable(client,name):
    return client.post(f"/api/admin/access/{name}/rotate",auth=ADMIN).raise_for_status().json()["password"]

def login(client,name,key):
    client.auth=None
    return client.post("/login",headers={"Origin":"http://127.0.0.1:8001"},
        data=dict(username=name,password=key),follow_redirects=False)

def test_permissions(client):
    assert client.get("/api/admin/access").json()=={"viewer":False,"responder":False}
    key=enable(client,"viewer")
    assert login(client,"viewer","bad").status_code==401
    assert login(client,"viewer",key).status_code==303
    assert client.get("/api/session").json()["role"]=="Viewer"
    assert client.post("/api/investigate",json={"kind":"User"}).status_code==200
    for path in ("/api/cases/1","/api/imports","/api/admin/access/responder/rotate","/api/copilot/ask"):
        assert client.post(path).status_code==403
    for path in ("/api/admin/access","/api/admin/audit","/api/copilot/history"):
        assert client.get(path).status_code==403
    client.cookies.clear()
    assert login(client,"viewer",key).status_code==303
    from fastapi.testclient import TestClient
    from backend.main import app
    with TestClient(app,base_url="http://127.0.0.1:8001") as admin:
        assert admin.post("/api/admin/access/viewer/disable",auth=ADMIN).status_code==200
        records=admin.get("/api/admin/audit",auth=ADMIN).json()
        assert key not in str(records)
        assert any(r["status"]==403 and r["actor"]=="viewer" for r in records)
    assert client.get("/api/session").status_code==401

def test_inbox_and_case_actor(client):
    for file in Path("samples").glob("*"):
        assert send(client,file.name,file.read_bytes()).status_code==200
    i=client.get("/api/incidents").json()["items"][0]["id"]
    n=client.get("/api/notifications").raise_for_status().json()
    assert n["unread"]==1
    for _ in range(2):
        assert client.post("/api/notifications/read",params=dict(notice=n["items"][0]["notice"])).status_code==200
    assert client.get("/api/notifications").json()["unread"]==0
    key=enable(client,"responder")
    assert login(client,"responder",key).status_code==303
    assert client.get("/api/notifications").json()["unread"]==1
    assert client.post("/api/imports").status_code==403
    path=f"/api/cases/{i}"
    assert client.post(path,json=dict(state="Open",priority="High",severity="High",owner="A",version=0)).status_code==201
    assert client.get("/api/cases").json()["items"][0]["state"]=="Open"
    assert client.get(path).json()[0]["actor"]=="responder"
    assert client.get("/api/notifications").json()["unread"]==2

