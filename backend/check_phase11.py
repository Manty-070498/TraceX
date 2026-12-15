import argparse
from .check_phase10 import client,require
from .access import password

def verify(live):
    with client(live) as c:
        path="/api/wazuh/status"
        require(c.get(path).status_code==401,"Check server version and access control")
        c.auth=("analyst",password())
        response=c.get(path)
        if response.status_code==404:
            raise SystemExit("Old dashboard on port 8001. Stop the old terminal and start Phase-11-Live-Wazuh.ps1.")
        data=response.raise_for_status().json()
        print("Reader:",data["state"],"| Alerts stored:",data["total"],"| Last receipt:",data["received"])
        if live:
            require(data["state"]=="connected","No current reader heartbeat")
            require(data["total"]>0,"Waiting for the first reader alert")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    verify(parser.parse_args().live)

