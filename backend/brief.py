"""Incident briefs use allowlisted observations. No action is executed."""
import json
import os
from collections import defaultdict
from datetime import datetime
import httpx

GUIDE = {
    "Failed login": ("Failed authentication", "Compare failed attempts with the user's normal devices and source addresses.",
                     "If attempts continue, review authentication controls with the identity team."),
    "Successful login": ("A login succeeded", "Verify the login with the account owner and check the session and MFA logs.",
                         "If unauthorized, coordinate session revocation and a credential reset."),
    "Unusual successful login": ("A successful login was flagged as unusual", "Verify the login with the account owner and check the session and MFA logs.",
                                 "If unauthorized, coordinate session revocation and a credential reset."),
    "Suspicious PowerShell activity": ("PowerShell activity was flagged", "Check script block logs, the parent process and approved maintenance records.",
                                       "If malicious execution is confirmed, preserve the relevant logs and coordinate host isolation."),
    "Administrator group change": ("Administrator group membership changed", "Identify who made the change and whether a member was added or removed. Check the approval record.",
                                   "If unauthorized, restore the approved group membership after preserving the change record."),
    "Unusual outbound transfer": ("An outbound transfer was flagged", "Check the destination, volume and data classification against normal transfers.",
                                  "If the transfer is unauthorized, coordinate containment with the network team and assess the affected data."),
}

def brief(case):
    events=case["events"]
    groups=defaultdict(list)
    for event in events:
        groups[event["activity"]].append(event)
    findings=[]
    for activity,group in groups.items():
        label,check,remedy=GUIDE.get(activity,("Additional activity observed","Review the original records.","Escalate confirmed unauthorized activity."))
        findings.append(dict(label=label,count=len(group),first=group[0]["time"],
                             ids=[e["id"] for e in group],check=check,remedy=remedy))
    start,end=events[0]["time"],events[-1]["time"]
    minutes=(datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds()/60
    failures=len(groups.get("Failed login",[]))
    lead=f"{failures} failed sign-ins preceded a successful login" if failures else "An unusual successful login was recorded"
    follow=[]
    for key,name in [("Suspicious PowerShell activity","flagged PowerShell activity"),
                     ("Administrator group change","an administrator group change"),
                     ("Unusual outbound transfer","an unusual outbound transfer")]:
        if key in groups:
            follow.append(name)
    summary=f"{lead} for {case['account']} on {case['host']}."
    if follow:
        summary+=" Later records include "+(" and ".join(follow) if len(follow)<3 else ", ".join(follow[:-1])+", and "+follow[-1])+"."
    caveat="The sequence warrants review. Account misuse has not been confirmed."
    if "Unusual outbound transfer" in groups:
        caveat+=" The transfer record alone does not establish data theft."
    return dict(summary=summary,caveat=caveat,start=start,end=end,minutes=round(minutes,2),
                findings=findings,ai_enabled=bool(local_model()))

def local_model():
    name=os.getenv("TRACEX_OLLAMA_MODEL","").strip()
    return name if "cloud" not in name.lower() else ""

def highlights(info,goal="triage"):
    """Only send category labels and counts. Only accept references to supplied findings."""
    model=local_model()
    if not model:
        return None
    tasks={
        "triage":"Prioritize the most urgent incident review findings.",
        "identity":"Prioritize evidence relevant to account ownership and access changes.",
        "impact":"Prioritize observations relevant to possible impact and data movement."
    }
    if goal not in tasks:
        return None
    choices=[dict(index=i,label=f["label"],count=f["count"]) for i,f in enumerate(info["findings"])]
    limit=min(3,len(choices))
    schema={"type":"object","properties":{"focus":{"type":"array","items":{"type":"integer",
            "minimum":0,"maximum":len(choices)-1},"minItems":1,"maxItems":limit}},"required":["focus"]}
    try:
        response=httpx.post("http://127.0.0.1:11434/api/generate",trust_env=False,timeout=100,
            json={"model":model,"stream":False,"keep_alive":0,"format":schema,"options":{"temperature":0,"num_ctx":512,"num_predict":48,"num_thread":2,"num_gpu":0},
                  "prompt":tasks[goal]+" Select up to three indices from the list in priority order. Return only JSON with a focus array of integers. "+json.dumps(choices)})
        response.raise_for_status()
        output=json.loads(response.json()["response"])["focus"]
        if (isinstance(output,list) and 1<=len(output)<=limit and
            all(type(i) is int and 0<=i<len(choices) for i in output) and len(set(output))==len(output)):
            return [info["findings"][i]["ids"][0] for i in output]
    except httpx.TimeoutException:
        raise TimeoutError('Local ranking timed out') from None
    except (httpx.HTTPError,KeyError,TypeError,ValueError,RecursionError):
        pass
    return None


