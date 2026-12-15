from io import BytesIO
from types import SimpleNamespace
from unittest.mock import MagicMock
import pytest
from backend import deploy, wazuh_live, cloud_chat
from fastapi import HTTPException

def test_exact_mount_required():
    mount={"Type":"volume","Destination":deploy.LOG_DIR,"Name":"example_logs"}
    assert deploy.volume_for([mount])=="example_logs"
    for entries in ([],[dict(mount,Type="bind")],[mount,dict(mount,Destination=deploy.LOG_DIR+"/alerts")]):
        with pytest.raises(SystemExit):
            deploy.volume_for(entries)

def test_secret_only(tmp_path,monkeypatch):
    secret=tmp_path/"groq"
    monkeypatch.setenv("TRACEX_GROQ_FILE",str(secret))
    monkeypatch.setenv("GROQ_API_KEY","gsk_"+"x"*25)
    with pytest.raises(HTTPException):
        cloud_chat.credential()
    value="gsk_"+"y"*25
    secret.write_text(value)
    assert cloud_chat.credential()==value

def test_mounted_tail(tmp_path,monkeypatch):
    monkeypatch.setenv("TRACEX_READER_MODE","volume")
    monkeypatch.setenv("TRACEX_MANAGER","lab")
    path=tmp_path/"alerts.json"
    path.write_bytes(b"")
    monkeypatch.setattr(wazuh_live,"PATH",str(path))
    assert wazuh_live.select_manager(None)=="lab"
    proc=MagicMock()
    proc.stdout=BytesIO(b"")
    proc.poll.return_value=None
    popen=MagicMock(return_value=proc)
    monkeypatch.setattr(wazuh_live.subprocess,"Popen",popen)
    with pytest.raises(ConnectionError):
        wazuh_live.stream("lab",False,lambda *args:None)
    assert popen.call_args.args[0]==["tail","-n","0","-F",str(path)]

def test_prepare_never_binds_dashboard(monkeypatch,tmp_path):
    calls=[]
    monkeypatch.setattr(deploy,"discover",lambda n:("lab","vol","1000"))
    monkeypatch.setattr(deploy,"configuration",lambda *args:{})
    def collect(*args,**kw):
        calls.append(args)
        if "config" in args:
            return deploy.json.dumps({"services":{
              "app":{"ports":[{"host_ip":"127.0.0.1","published":"8001"}],"read_only":True,
                     "secrets":[{"source":"access"},{"source":"groq"}]},
              "reader":{"read_only":True,"volumes":[{"target":deploy.LOG_DIR,"read_only":True}]}}})
        return "dbid" if "ps" in args else ""
    monkeypatch.setattr(deploy,"run",collect)
    (tmp_path/".tracex-key").touch()
    monkeypatch.setattr(deploy,"ROOT",tmp_path)
    deploy.launch(SimpleNamespace(manager=None,action="prepare"))
    assert any("backend.recovery" in c for c in calls)
    assert sum("backend.container_probe" in c for c in calls)==2
    assert all(c[-1]=="db" for c in calls if "up" in c)
    assert all("down" not in c and "stop" not in c for c in calls)

def test_stop_does_not_require_manager(monkeypatch):
    calls=[]
    def collect(*args,**kw):
        calls.append(args)
        return ""
    monkeypatch.setattr(deploy,"run",collect)
    deploy.launch(SimpleNamespace(action="stop"))
    assert sum("ps" in c for c in calls)==2
    assert all("db" not in c for c in calls)


def test_file_secret_for_readonly_app(tmp_path,monkeypatch):
    from pathlib import Path
    cfg=(deploy.ROOT/"compose.live.yaml").read_text()
    assert "file: ./.tracex-groq" in cfg and "environment: GROQ_API_KEY" not in cfg
    for name in (".gitignore",".dockerignore"):
        assert ".tracex-groq*" in (deploy.ROOT/name).read_text()
    monkeypatch.setattr(deploy,"ROOT",tmp_path)
    monkeypatch.delenv("TRACEX_GROQ_FILE",raising=False)
    monkeypatch.setenv("TRACEX_PASSWORD","test-db")
    for char in ("x","x","y"):
        key="gsk_"+char*32
        monkeypatch.setenv("GROQ_API_KEY",key)
        env=deploy.configuration("manager","logs","1000")
        assert "GROQ_API_KEY" not in env
        assert (tmp_path/".tracex-groq").read_bytes()==key.encode()
        assert not list(tmp_path.glob(".tracex-groq-*"))
