import json
from pathlib import Path
from uuid import uuid4
from sqlalchemy.orm import Session
from sqlalchemy import text
from .storage import engine
from .ingest import ingest
from .correlation import reconcile

SAMPLE=Path(__file__).resolve().parents[1]/"demo"/"Wazuh.jsonl"

def check(db):
    data=SAMPLE.read_bytes().replace(b"demo-manager",uuid4().hex.encode())
    def run(blob):
        return ingest(db,"Wazuh","probe.jsonl",blob,"TraceX test")
    result=run(data)
    if result["added"]!=3 or not run(data)["replay"] or run(data+b"\n")["duplicates"]!=3:
        raise RuntimeError("Wazuh replay check failed")
    reconcile(db)
    linked=db.scalar(text("""SELECT count(*) FROM events e JOIN incident_events ie ON ie.event_id=e.id
        JOIN wazuh_alerts w ON e.id=w.event_id WHERE e.evidence_id=:id"""),{"id":result["id"]})
    if linked!=3:
        raise RuntimeError("Wazuh event correlation failed")

if __name__=="__main__":
    with Session(engine()) as db:
        check(db)
        db.rollback()
    print("Phase 07 passed | 3 simulated Wazuh alerts correlated | replay blocked | test rows rolled back")
