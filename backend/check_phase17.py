import sys
from .check_phase10 import client,password,require

def verify(live=False):
    with client(live) as c:
        require(c.get("/api/admin/audit").status_code==401,"Unexpected public audit access")
        c.auth=("analyst",password())
        require(c.get("/api/session").json()["role"]=="Administrator","Administrator unavailable")
        require("viewer" in c.get("/api/admin/access").raise_for_status().json(),"Role controls unavailable")
        require("unread" in c.get("/api/notifications").raise_for_status().json(),"Inbox unavailable")
        c.get("/api/admin/audit").raise_for_status()
        print("Verified administrator access, notifications and audit history.")

if __name__=="__main__":
    verify("--live" in sys.argv)

