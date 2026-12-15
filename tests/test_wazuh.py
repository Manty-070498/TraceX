import json
from io import BytesIO
from backend.check_phase07 import SAMPLE
from backend.wazuh_live import batches
from tests.test_ingest import client, send

def test_wazuh(client):
    payload=SAMPLE.read_bytes()
    assert b"".join(batches(BytesIO(payload)))==payload
    result=send(client,"Wazuh.jsonl",payload)
    assert result.json()["added"]==3
    assert send(client,"Wazuh.jsonl",payload).json()["replay"]
    items=[json.loads(line) for line in payload.splitlines()]
    hits={"hits":{"hits":[{"_source":i} for i in items]}}
    assert send(client,"Wazuh.json",json.dumps(hits).encode()).json()["duplicates"]==3
    case,=client.get("/api/incidents").json()["items"]
    assert len(case["events"])==3
    assert case["events"][0]["wazuh"]["agent_id"]=="007"
    rows=client.get("/api/events?source=Wazuh&q=60122").json()["items"]
    assert len(rows)==2 and rows[0]["time"].endswith("05:31:00+00:00") and rows[1]["time"].endswith("05:30:00+00:00")
    assert rows[0]["original"].endswith("+0530")
    assert rows[0]["wazuh"]["severity"]=="Medium"

def test_agent_separation(client):
    items=[json.loads(line) for line in SAMPLE.read_bytes().splitlines()]
    items[2]["agent"]["id"]="008"
    data=b"broken\n"+b"\n".join(json.dumps(i).encode() for i in items)
    result=send(client,"Wazuh.jsonl",data).json()
    assert result["added"]==3 and result["rejected"]==1
    assert not client.get("/api/incidents").json()["items"]
