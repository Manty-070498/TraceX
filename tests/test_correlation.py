import json
from pathlib import Path
from sqlalchemy.orm import Session
from backend import log_api
from backend.correlation import reconcile, severity
from tests.test_ingest import client, send

def cases(client):
    response = client.get("/api/incidents")
    assert response.status_code==200
    return response.json()["items"]

def test_samples_late_and_replay(client,monkeypatch):
    monkeypatch.setenv("TRACEX_WINDOW_MINUTES","15")
    for filename in ("Network.csv","Windows.csv","PowerShell.json"):
        data = Path("samples",filename).read_bytes()
        assert send(client,filename,data).status_code==200
        if filename=="Network.csv":
            assert cases(client)==[]
        if filename=="Windows.csv":
            partial, = cases(client)
            assert partial["risk"]==80
    assert send(client,filename,data).json()["replay"]
    with Session(log_api.database()) as db, db.begin():
        assert reconcile(db)==1
    case, = cases(client)
    assert case["id"]==partial["id"]
    assert (case["risk"],case["severity"])==(100,"Critical")
    times=[e["time"] for e in case["events"]]
    assert len(times)==6 and times==sorted(times)
    assert sum(int(e["reason"].split()[0]) for e in case["events"])==100
    monkeypatch.setenv("TRACEX_WINDOW_MINUTES","5")
    with Session(log_api.database()) as db, db.begin():
        reconcile(db)
    assert cases(client)[0]["risk"]==55

def test_boundaries_and_shared_ip(client,monkeypatch):
    monkeypatch.setenv("TRACEX_WINDOW_MINUTES","15")
    def row(time,host="A",user="u",activity="Administrator group change"):
        return dict(timestamp="2026-01-01T"+time+"Z",host=host,account=user,ip="192.0.2.1",activity=activity)
    def upload(rows):
        assert send(client,"Windows.json",json.dumps(rows).encode()).status_code==200
    upload([row("10:00:00",activity="Unusual successful login"),row("10:01:00","B"),
            row("10:02:00",user="v"),row("10:15:01"),row("09:59:00"),row("10:01:00",user="")])
    assert cases(client)==[]
    upload([row("10:15:00"),row("10:12:00")])
    case,=cases(client)
    assert len(case["events"])==3 and case["risk"]==45

def test_severity():
    assert [severity(i) for i in (39,40,59,60,79,80)]==["Low","Medium","Medium","High","High","Critical"]
