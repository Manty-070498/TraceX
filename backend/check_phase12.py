"""Verify readiness and optionally request a ranking of existing finding labels."""
import argparse


from .check_phase10 import client
from .access import password

def check(live=False):
    with client(live) as c:
        path="/api/ai/status"
        if c.get(path).status_code!=401:
            raise SystemExit("Expected protected TraceX endpoint")
        c.auth=("analyst",password())
        response=c.get(path)
        if response.status_code==404:
            raise SystemExit("Previous server detected. Restart using Phase-12-Local-AI.ps1.")
        data=response.raise_for_status().json()
        print("Local AI:",data["state"],"| Model:",data["model"],"| Available MiB:",data["free_mib"])
        cases=c.get("/api/incidents").raise_for_status().json()["items"]
        if cases:
            if not all(i["brief"]["findings"] for i in cases):
                raise SystemExit("Missing offline findings")
            print("Offline incident findings available:",sum(len(i["brief"]["findings"]) for i in cases))
        if live:
            if data["state"]!="ready":
                raise SystemExit("Model not ready. Check the Incidents panel.")
            if not cases:
                raise SystemExit("Import sample logs to verify prioritization.")
            case=cases[0]
            result=c.post(f"/api/incidents/{case['id']}/highlights",headers={"X-TraceX-Review":"1"},timeout=115).raise_for_status().json()
            valid={e["id"] for e in case["events"]}
            if result["mode"]!="ollama" or not result["event_ids"] or not set(result["event_ids"])<=valid:
                raise SystemExit("No verified AI output. Offline mode retained.")
            print("Verified local AI ranking. Evidence references:",result["event_ids"])

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--live",action="store_true")
    check(parser.parse_args().live)

