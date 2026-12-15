from collections import deque
from backend import access
from tests.test_ingest import client

def test_cooldown_and_recovery(client,monkeypatch):
    clock=[500]
    monkeypatch.setattr(access,"monotonic",lambda:clock[0])
    monkeypatch.setattr(access,"failures",deque([499]*10,maxlen=10))
    assert client.get("/api/session").status_code==429
    assert client.post("/login",headers={"Origin":"http://127.0.0.1:8001"},data={"username":"analyst","password":"test-only"}).status_code==429
    clock[0]+=61
    assert client.get("/api/session").status_code==200
    assert not access.failures

def test_browser_restrictions(client):
    for site in ("same-site","cross-site"):
        assert client.post("/api/logout",headers={"Sec-Fetch-Site":site}).status_code==403
    r=client.get("/api/session")
    assert r.headers["cross-origin-resource-policy"]=="same-origin"
    assert "microphone=()" in r.headers["permissions-policy"]
    assert "frame-src 'none'" in r.headers["content-security-policy"]

def test_session_replacement(client):
    client.auth=None
    def login():
        return client.post("/login",headers={"Origin":"http://127.0.0.1:8001"},
            data={"username":"analyst","password":"test-only"},follow_redirects=False)
    assert login().status_code==303
    old=client.cookies.get(access.COOKIE)
    assert login().status_code==303
    assert old not in access.sessions
    assert client.get("/api/session").status_code==200
    client.post("/logout")
    assert client.get("/api/session").status_code==401



def test_browser_logout_returns_login_form(client):
    client.auth=None
    headers={"Origin":"http://127.0.0.1:8001","Sec-Fetch-Site":"same-origin"}
    assert client.get("/login").headers["referrer-policy"]=="same-origin"
    form={"username":"analyst","password":"test-only"}
    assert client.post("/login",data=form,headers=headers,follow_redirects=False).status_code==303
    assert client.get("/api/session").headers["referrer-policy"]=="same-origin"
    for origin in ("null","https://other.invalid"):
        assert client.post("/logout",headers={**headers,"Origin":origin}).status_code==403
    assert client.get("/api/session").status_code==200
    result=client.post("/logout",headers=headers,follow_redirects=True)
    assert result.history[0].status_code==303
    assert result.url.path=="/login" and 'name="password"' in result.text
    assert client.get("/api/session").status_code==401
