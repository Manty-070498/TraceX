from pathlib import Path
from backend.correlation import reconcile
from backend import log_api
from sqlalchemy.orm import Session
from tests.test_ingest import client, send

def test_attack_reviews(client,monkeypatch):
    monkeypatch.setenv("TRACEX_WINDOW_MINUTES","15")
    for file in Path("samples").glob("*"):
        assert send(client,file.name,file.read_bytes()).status_code==200
    def load():
        return client.get("/api/incidents").json()["items"][0]
    case=load()
    events=case["events"]
    assert [e["attack"]["suggestion"] for e in events]==[None,None,"T1078","T1059.001",None,None]
    assert events[2]["attack"]["supporting"]==[e["id"] for e in events[:2]]
    url="/api/incidents/{}/events/{}/reviews".format(case["id"],events[3]["id"])
    body=dict(analyst="test",note="Authorized admin task",previous=0,ruleset="1.0",technique="unmapped")
    for bad in [dict(analyst=" "),dict(note=" "),dict(technique="T0000")]:
        assert client.post(url,json={**body,**bad}).status_code==422
    assert client.post("/api/incidents/999/events/999/reviews",json=body).status_code==404
    saved=client.post(url,json=body)
    assert saved.status_code==201
    assert client.post(url,json=body).status_code==409
    body.update(previous=saved.json()["id"],technique="T1059.001",note="Reviewed script log")
    assert client.post(url,json=body).status_code==201
    with Session(log_api.database()) as db, db.begin():
        reconcile(db)
    updated=load()
    assert updated["risk"]==case["risk"]==100
    history=updated["events"][3]["attack"]["history"]
    assert [r["technique"] for r in history]==["T1059.001","unmapped"]
    assert not updated["events"][2]["attack"]["history"]
