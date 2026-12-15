from sqlalchemy.orm import Session
from sqlalchemy import text
from .storage import engine
from .attack import annotate, RULESET
from .correlation import report

def check():
    with Session(engine()) as db:
        if not db.scalar(text("SELECT 1 FROM pg_trigger WHERE tgname='protect_attack_reviews' AND tgrelid='attack_reviews'::regclass AND tgenabled='O'")):
            raise RuntimeError("Review protection missing")
        data = annotate(db,report(db,0))
        print(f"Phase 05 | ATT&CK rules v{RULESET} | Review protection enabled")
        for case in data["items"]:
            keys = [e["attack"]["suggestion"] for e in case["events"]]
            print("Incident",case["id"],"Risk",case["risk"],"Events",len(keys),"Suggestions",
                  [k for k in keys if k],"Unmapped",keys.count(None))

if __name__=="__main__":
    check()
