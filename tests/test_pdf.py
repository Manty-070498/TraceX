from pathlib import Path
from tests.test_ingest import client,send
from backend.pdf_report import render,snapshot,mapping
from backend import log_api

def test_download(client):
    assert client.get("/api/incidents/999/report.pdf").status_code==404
    for f in Path("samples").glob("*"):
        assert send(client,f.name,f.read_bytes()).status_code==200
    case,=client.get("/api/incidents").json()["items"]
    n=case["id"]
    response=client.get(f"/api/incidents/{n}/report.pdf")
    assert response.status_code==200
    assert response.headers["content-type"]=="application/pdf"
    assert response.headers["cache-control"]=="no-store"
    assert f"TraceX-Incident-{n}.pdf" in response.headers["content-disposition"]
    assert response.content.startswith(b"%PDF-") and response.content.strip().endswith(b"%%EOF")
    data=snapshot(log_api.database(),n)
    assert len(data["files"])==3 and all(f["stored"]==f["observed"] for f in data["files"])
    data["files"][0]["observed"]="0"*64
    data["events"][0]["activity"]="<a href='bad'>&"+"x"*2000
    assert render(data).startswith(b"%PDF-")
    assert mapping(data["events"][3])[0].startswith("T1059.001")
