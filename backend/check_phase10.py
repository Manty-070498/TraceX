"""Verify access, read-only incident retrieval and PDF export on the selected database."""
import argparse
from contextlib import contextmanager
import httpx
from .access import password
from .main import app

BASE="http://127.0.0.1:8001"

@contextmanager
def client(live):
    if live:
        with httpx.Client(base_url=BASE,trust_env=False,timeout=20) as session:
            yield session
    else:
        from fastapi.testclient import TestClient
        with TestClient(app,base_url=BASE) as session:
            yield session

def require(ok,message):
    if not ok:
        raise RuntimeError(message)

def verify(live=False):
    with client(live) as c:
        require(c.get("/api/health").status_code==200,"Database unavailable")
        require(c.get("/api/incidents").status_code==401,"Unexpected public access. Check the server on port 8001.")
        require(c.get("/api/incidents",auth=("analyst","invalid")).status_code==401,"Bad credential accepted")
        c.auth=("analyst",password())
        index=c.get("/")
        require(index.status_code==200 and "TraceX" in index.text,"Frontend unavailable")
        data=c.get("/api/incidents").raise_for_status().json()
        if data["items"]:
            case=data["items"][0]
            require(case["brief"]["findings"] and case["events"],"Missing incident evidence")
            pdf=c.get(f"/api/incidents/{case['id']}/report.pdf")
            require(pdf.status_code==200 and pdf.content.startswith(b"%PDF-"),"PDF unavailable")
            print("Verified incident",case["id"],"with",len(case["events"]),"events and PDF export")
        else:
            print("No incidents yet. Import the sample logs to test live PDF generation.")
        print("Phase 10 access and database checks passed", "(live HTTP)" if live else "(in-process)")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    verify(parser.parse_args().live)
