from pathlib import Path
from tests.test_ingest import client,send

def test_lookup_and_history(client):
    assert client.get("/api/copilot/history").json()==[]
    for p in Path("samples").glob("*"):
        assert send(client,p.name,p.read_bytes()).status_code==200
    case,=client.get("/api/copilot/cases").json()
    path="/api/copilot/ask"
    query=dict(incident=case["id"],question="Show the timeline")
    assert client.post(path,json=query).status_code==400
    def ask(**kw):
        return client.post(path,json={**query,**kw},headers={"X-TraceX-Review":"1"})
    reply=ask().json()
    assert "Failed login" in reply["answer"]
    key=reply["thread"]
    assert "100/100" in ask(thread=key,question="risk score").json()["answer"]
    assert ask(thread=key,incident=None,mode="general").status_code==409
    assert ask(question="gsk_example").status_code==422
    assert len(client.get("/api/copilot/history/"+key).json())==2
    assert len(client.get("/api/copilot/history").json())==1

def test_cloud_boundaries(client,monkeypatch):
    import httpx
    import json
    monkeypatch.setenv("GROQ_API_KEY","gsk_"+"x"*30)
    calls=[]
    def fake(url,**kw):
        calls.append(kw["json"])
        assert kw["json"]["model"]=="openai/gpt-oss-20b"
        assert not kw["follow_redirects"]
        return httpx.Response(200,request=httpx.Request("POST",url),json={"choices":[{"message":{"content":"Test answer"}}]})
    monkeypatch.setattr(httpx,"post",fake)
    def post(**data):
        return client.post("/api/copilot/ask",headers={"X-TraceX-Review":"1"},json=data)
    general=post(mode="general",question="What is a SOC?").json()
    assert general["answer"]=="Test answer"
    assert post(mode="general",thread=general["thread"],question="And SIEM?").status_code==200
    assert len(calls[-1]["messages"])==4
    assert post(mode="general",question="password = no").status_code==422
    for p in Path("samples").glob("*"):
        send(client,p.name,p.read_bytes())
    case,=client.get("/api/copilot/cases").json()
    assert post(mode="soc",incident=case["id"],question="Explain alex on LAB-01 at 192.0.2.10").status_code==200
    payload=json.dumps(calls[-1])
    assert "Failed authentication" in payload
    assert all(v not in payload for v in ("alex","LAB-01","192.0.2.10","Windows.csv","gsk_"))
    assert len(calls)==3

def test_delete_one_chat(client):
    for p in Path("samples").glob("*"):
        assert send(client,p.name,p.read_bytes()).status_code==200
    case,=client.get("/api/copilot/cases").json()
    headers={"X-TraceX-Review":"1"}
    def ask(**kw):
        return client.post("/api/copilot/ask",headers=headers,
            json=dict(incident=case["id"],question="Show the timeline",**kw))
    first=ask().json()["thread"]
    assert ask(thread=first).status_code==200
    second=ask().json()["thread"]
    base="/api/copilot/history"
    url=base+"/"+first
    assert client.delete(url).status_code==400
    assert len(client.get(url).json())==2
    assert client.delete(url,headers=headers).status_code==200
    assert client.get(url).json()==[]
    assert client.delete(url,headers=headers).status_code==410
    assert ask(thread=first).status_code==409
    assert [r["thread"] for r in client.get(base).json()]==[second]
    assert len(client.get(base+"/"+second).json())==1
    assert client.get("/api/copilot/cases").json()==[case]

def test_sensitive_context(client):
    from backend.cloud_chat import redact
    for prefix in ("github_pat_","ghp_","xoxb-","sk-","gsk_"):
        value=prefix+"x"*35
        r=client.post("/api/copilot/ask",headers={"X-TraceX-Review":"1"},
                      json=dict(mode="general",question=value))
        assert r.status_code==422
        assert redact(value,None)=="[credential omitted]"
    assert client.get("/api/copilot/history").json()==[]
    assert redact("How do I rotate a token?",None)=="How do I rotate a token?"
