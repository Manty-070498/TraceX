import sys
from .check_phase10 import client,require,password

def verify(live=False):
    with client(live) as c:
        require(c.get("/api/cases").status_code == 401,"Case access is public")
        c.auth=("analyst",password())
        data=c.get("/api/cases").raise_for_status().json()
        if data["items"]:
            row=data["items"][0]
            history=c.get("/api/cases/"+str(row["id"])).raise_for_status().json()
            require(len(history)==(row["version"] or 0),"History changed or incomplete")
        print("Verified case access and queue.")

if __name__=="__main__":
    verify("--live" in sys.argv)

