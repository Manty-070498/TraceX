from pathlib import Path
import httpx
from tests.test_ingest import client,send

def test_summary_and_optional_ai(client,monkeypatch):
    monkeypatch.delenv("TRACEX_OLLAMA_MODEL",raising=False)
    monkeypatch.setenv("TRACEX_WINDOW_MINUTES","15")
    for path in Path("samples").glob("*"):
        assert send(client,path.name,path.read_bytes()).status_code==200
    case,=client.get("/api/incidents").json()["items"]
    info=case["brief"]
    assert info["minutes"]==12 and len(info["findings"])==5
    assert "data theft" in info["caveat"] and not info["ai_enabled"]
    assert sorted(i for f in info["findings"] for i in f["ids"])==sorted(e["id"] for e in case["events"])
    url=f"/api/incidents/{case['id']}/highlights"
    def fetch():
        return client.post(url,headers={"X-TraceX-Review":"1"}).json()
    assert fetch()["mode"]=="offline"
    monkeypatch.setenv("TRACEX_OLLAMA_MODEL","test-fixture")
    monkeypatch.setattr("backend.log_api.readiness",lambda:dict(state="ready"))
    def mock(url,**kw):
        prompt=kw["json"]["prompt"]
        assert all(v not in prompt for v in ["alex","192.0.2.10","LAB-01","Windows.csv"])
        return httpx.Response(200,json={"response":output},request=httpx.Request("POST",url))
    monkeypatch.setattr(httpx,"post",mock)
    output='{"focus":[1,0]}'
    assert fetch()["event_ids"]==[info["findings"][i]["ids"][0] for i in (1,0)]
    for output in ['{"focus":[99]}','{"focus":[0,0]}','bad']:
        assert fetch()["mode"]=="offline"
    assert client.post(url).status_code==400

def test_wazuh_brief(client):
    from backend.check_phase07 import SAMPLE
    assert send(client,"Wazuh.jsonl",SAMPLE.read_bytes()).status_code==200
    case,=client.get("/api/incidents").json()["items"]
    assert len(case["brief"]["findings"])==2
    assert "PowerShell" not in case["brief"]["summary"]
