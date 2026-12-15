from pathlib import Path
from tests.test_ingest import client,send
from backend.investigate import assess

def test_investigation(client):
    for path in Path("samples").glob("*"):
        assert send(client,path.name,path.read_bytes()).status_code==200
    def lookup(**kwargs):
        return client.post("/api/investigate",json={"kind":"User",**kwargs}).raise_for_status().json()
    assert lookup(query="%")["items"]==[]
    assert lookup(query="ALE")["items"][0]["identity"]=="alex"
    profile=lookup(selected="alex")
    assert profile["profile"]["total"]==6
    assert profile["profile"]["score"]==100
    assert len(profile["incidents"])==1
    assert {r["name"]:{a["activity"]:a["total"] for a in r["activities"]} for r in profile["related"]["ip"]} == {
        "192.0.2.10":{"Failed login":2,"Unusual successful login":1,"Administrator group change":1},
        "198.51.100.8":{"Unusual outbound transfer":1},
    }
    assert len(lookup(selected="alex",outcome="Failed")["events"])==2
    assert len(lookup(selected="alex",outcome="Successful")["events"])==1
    assert lookup(kind="IP",selected="192.0.2.10")["related"]["account"]==[dict(name="alex",total=4)]

def test_pages(client):
    payload="timestamp,activity,host,account,ip,record_id\n"+"".join(
        f"2026-01-01T10:00:{i:02}Z,Failed login,H,A,2001:db8::1,{i}\n" for i in range(26))
    assert send(client,"Windows.csv",payload.encode()).status_code==200
    def page(offset):
        return client.post("/api/investigate",json=dict(kind="IP",selected="2001:0db8::1",offset=offset)).raise_for_status().json()
    a,b=page(0),page(25)
    assert a["more"] and not b["more"]
    assert len({r["id"] for r in a["events"]+b["events"]})==26
    assert a["profile"]["score"]==60

def test_signals():
    assert assess(dict(incident_score=30,failed=3,alert_score=80))["score"]==80

