import sys
from .check_phase10 import client,password,require

def verify(live=False):
    with client(live) as c:
        path="/api/investigate"
        require(c.post(path,json={"kind":"User"}).status_code==401,"Unexpected public access")
        c.auth=("analyst",password())
        for kind in ("User","IP"):
            rows=c.post(path,json={"kind":kind}).raise_for_status().json()["items"]
            if rows:
                data=c.post(path,json={"kind":kind,"selected":rows[0]["identity"]}).raise_for_status().json()
                require(data["events"] and data["profile"]["identity"]==rows[0]["identity"],"Profile unavailable")
        print("Verified investigation access and search for users and IP addresses.")

if __name__=="__main__":
    verify("--live" in sys.argv)

