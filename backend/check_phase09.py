from .pdf_report import render,snapshot
from .storage import engine
from .correlation import report
from sqlalchemy.orm import Session

if __name__=="__main__":
    db=engine()
    with Session(db) as session:
        items=report(session,0)["items"]
    if items:
        sample=snapshot(db,items[0]["id"])
        if not render(sample).startswith(b"%PDF-"):
            raise RuntimeError("PDF verification failed")
        print("Phase 09 PDF verified for incident",sample["id"])
    else:
        print("No incidents available for a live PDF check.")
