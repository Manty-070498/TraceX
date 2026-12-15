from .check_phase10 import client,require,password

def verify():
    with client(True) as c:
        require(c.get("/api/session").status_code==401,"Unexpected public session")
        c.auth=("analyst",password())
        r=c.get("/api/session").raise_for_status()
        require(r.headers.get("cross-origin-resource-policy")=="same-origin","Check deployed image")
        require("no-store" in r.headers.get("cache-control",""),"Missing cache protection")
        require(r.json()["role"]=="Administrator","Check administrator access")
        print("Verified Phase 18 access and response headers.")

if __name__=="__main__":
    verify()

