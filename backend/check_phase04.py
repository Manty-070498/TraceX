from sqlalchemy.orm import Session
from .correlation import reconcile, report
from .storage import engine

if __name__ == "__main__":
    with Session(engine()) as db, db.begin():
        count = reconcile(db)
        first = report(db,0)
        if count and not first["items"]:
            raise RuntimeError("Incident report unavailable")
    print(f"Phase 04 correlation complete. Active incidents: {count}")
    for case in first["items"][:3]:
        print(f"Incident #{case['id']} | {case['severity']} {case['risk']}/100 | {len(case['events'])} events")
