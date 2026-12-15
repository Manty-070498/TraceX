from sqlalchemy.orm import Session
from .storage import engine
from .correlation import report
from .brief import brief,local_model

if __name__=="__main__":
    with Session(engine()) as db:
        cases=report(db,0)["items"]
        for case in cases:
            details=brief(case)
            refs=[i for f in details["findings"] for i in f["ids"]]
            if sorted(refs)!=sorted(e["id"] for e in case["events"]):
                raise RuntimeError("Incomplete event links")
            print("Incident",case["id"],"| findings",len(details["findings"]),"| event references",len(refs))
    print("Phase 08 | Offline summaries ready | Optional Ollama configured:",bool(local_model()))
