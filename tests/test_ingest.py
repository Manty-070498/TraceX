from pathlib import Path
import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from backend import log_api
from backend.main import app
from backend.ingest import MAX_BYTES
from hashlib import sha256
import pytest

@pytest.fixture
def client(monkeypatch):
    db = sa.create_engine("sqlite://",poolclass=sa.pool.StaticPool,connect_args={"check_same_thread":False})
    with db.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg,"head")
    monkeypatch.setattr(log_api,"database",lambda:db)
    monkeypatch.setattr("backend.access.password",lambda: "test-only")
    with TestClient(app,base_url="http://127.0.0.1:8001") as c:
        c.auth=("analyst","test-only")
        yield c
    db.dispose()

def send(client,file,data):
    return client.post("/api/imports",params=dict(source=file.split(".")[0],filename=file,actor="tester"),
        content=data,headers={"content-type":"application/octet-stream"})

def test_samples(client):
    for path in Path("samples").glob("*"):
        data=path.read_bytes()
        result=send(client,path.name,data).json()
        assert result["sha256"]==sha256(data).hexdigest()
        assert send(client,path.name,data).json()["replay"]
        assert send(client,path.name,data+b"\n").json()["added"]==0
    rows=client.get("/api/events").json()["items"]
    assert len(rows)==6 and rows[0]["time"].endswith("04:30:00+00:00")
    assert len(client.get("/api/events?q=FAILED").json()["items"])==2
    assert len(client.get("/api/events?source=Network").json()["items"])==1
    assert client.get("/api/rejections").json()[0]["row_number"]==2

def test_rollback(client):
    for data in [b"[]", b"{", b"bad", b""]:
        assert send(client,"Windows.json",data).status_code==422
    assert send(client,"Network.csv",b"x"*(MAX_BYTES+1)).status_code==413
    with log_api.database().connect() as conn:
        assert conn.exec_driver_sql("SELECT COUNT(*) FROM evidence").scalar()==0

def test_probe(client):
    from backend.check_phase03 import check
    from sqlalchemy.orm import Session
    with Session(log_api.database()) as db:
        check(db)
        db.rollback()
    assert not client.get("/api/events").json()["items"]

