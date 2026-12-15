from uuid import uuid4
from sqlalchemy.orm import Session
from .storage import engine
from .ingest import ingest

def check(db):
    tag = uuid4().hex
    data = ("timestamp,activity,host,record_id\n"
            f"2026-12-15T10:00:00+05:30,Test,{tag},1\n"
            f"2026-12-15T10:01:00,Unknown offset,{tag},2\n").encode()
    def run(payload):
        return ingest(db, "Windows", "probe.csv", payload, "Phase 03 test")
    result = run(data)
    if result["added"] != 1 or result["rejected"] != 1 or not run(data)["replay"]:
        raise RuntimeError("Import or replay check failed")
    if run(data+b"\n")["duplicates"] != 1:
        raise RuntimeError("Duplicate check failed")

if __name__ == "__main__":
    with Session(engine()) as db:
        check(db)
        db.rollback()
    print("Phase 03 PostgreSQL checks passed. Test rows rolled back.")
