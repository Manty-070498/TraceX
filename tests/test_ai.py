import httpx
import pytest
from backend import local_ai as ai
from tests.test_ingest import client

@pytest.mark.parametrize("models,memory,state",[
    ([],2048,"missing"),
    ([{"name":"test","remote_host":"external"}],2048,"missing"),
    ([{"name":"test"}],500,"memory"),
    ([{"name":"test"}],2048,"ready")])
def test_status(client,monkeypatch,models,memory,state):
    monkeypatch.setenv("TRACEX_OLLAMA_MODEL","test")
    monkeypatch.setattr(ai,"available_mib",lambda:memory)
    def fake(url,**kwargs):
        assert url=="http://127.0.0.1:11434/api/tags" and not kwargs["trust_env"]
        return httpx.Response(200,json={"models":models},request=httpx.Request("GET",url))
    monkeypatch.setattr(httpx,"get",fake)
    assert client.get("/api/ai/status").json()["state"]==state

def test_offline(client,monkeypatch):
    monkeypatch.setenv("TRACEX_OLLAMA_MODEL","test")
    def offline(*args,**kwargs):
        raise httpx.ConnectError("unavailable")
    monkeypatch.setattr(httpx,"get",offline)
    assert client.get("/api/ai/status").json()["state"]=="offline"
    monkeypatch.setenv("TRACEX_OLLAMA_MODEL","test:cloud")
    assert ai.readiness()["state"]=="disabled"
    assert client.post("/api/incidents/2/highlights?goal=unknown").status_code==422

def test_small_model_memory_limits():
    assert ai.required_mib("qwen2.5:0.5b",397821319,3200)==640
    assert ai.required_mib("qwen2.5:0.5b",397821319,3000)==1280
    assert ai.required_mib("qwen2.5:0.5b",500000000,5000)==1280
    assert ai.required_mib("other",397821319,3200)==1280
