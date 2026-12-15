from datetime import datetime,timezone,timedelta
from unittest.mock import MagicMock
from io import BytesIO
import pytest
from sqlalchemy import text
from backend import wazuh_live as live,log_api
from backend.feed import pulse
from tests.test_ingest import client

def test_health_states(client):
    def state():
        return client.get("/api/wazuh/status").json()
    assert state()["state"]=="unknown"
    for value in ("connected","reconnecting","stopped"):
        with log_api.database().begin() as conn:
            pulse(conn,"manager",value,"test")
        assert state()["state"]==value and state()["total"]==0
    with log_api.database().begin() as conn:
        pulse(conn,"manager","connected","test")
        conn.execute(text("UPDATE reader_status SET updated=:t"),dict(t=datetime.now(timezone.utc)-timedelta(seconds=40)))
    assert state()["state"]=="stale"

def test_follow_and_backfill(client,monkeypatch):
    from backend.check_phase07 import SAMPLE
    monkeypatch.setattr(live,"readable",lambda name:True)
    def start(args,**kw):
        assert args[-3]==("50" if resumed else "0")
        proc=MagicMock()
        proc.stdout=BytesIO(SAMPLE.read_bytes())
        proc.poll.return_value=None
        return proc
    monkeypatch.setattr(live.subprocess,"Popen",start)
    for resumed in (False,True):
        with pytest.raises(ConnectionError):
            live.stream("manager",resumed,lambda *args:None)
        assert client.get("/api/wazuh/status").json()["total"]==3

def test_reconnect(monkeypatch):
    db=MagicMock()
    monkeypatch.setattr(live,"engine",lambda:db)
    monkeypatch.setattr(live,"select_manager",lambda n:"manager")
    states=[]
    monkeypatch.setattr(live,"pulse",lambda c,n,s,m:states.append(s))
    monkeypatch.setattr(live,"sleep",lambda n:None)
    def stream(name,resume,update):
        update("connected","reading")
        if not resume:
            raise ConnectionError()
        raise KeyboardInterrupt()
    monkeypatch.setattr(live,"stream",stream)
    live.monitor()
    assert states==["connected","reconnecting","connected","stopped"]
