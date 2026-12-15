"""Local Enterprise ATT&CK subset. Bump RULESET when mappings or references change."""
from datetime import timezone
from sqlalchemy import text

RULESET = "1.0"
CATALOG = {
    "T1059.001": ("PowerShell", "Execution", "1.6"),
    "T1078": ("Valid Accounts", "Initial Access / Persistence / Privilege Escalation / Stealth", "3.0"),
    "T1110": ("Brute Force", "Credential Access", "2.8"),
    "T1098.007": ("Additional Local or Domain Groups", "Persistence / Privilege Escalation", "1.1"),
    "T1041": ("Exfiltration Over C2 Channel", "Exfiltration", "2.4"),
}
TECHNIQUES = {key:dict(name=name,tactics=tactics,version=version,
    url="https://attack.mitre.org/techniques/"+key.replace(".","/")+"/")
    for key,(name,tactics,version) in CATALOG.items()}

def suggest(event, prior_failures):
    activity = event["activity"]
    if event["source"]=="Wazuh" and activity=="Successful login" and len(prior_failures)>=2:
        return "T1078","Low","Successful Windows authentication followed two failures. Verify the account owner and session."
    if (event["source"],activity)==("PowerShell","Suspicious PowerShell activity"):
        return "T1059.001","Medium","PowerShell was flagged after login. Check process and script logs for what ran and why."
    if (event["source"],activity)==("Windows","Unusual successful login") and len(prior_failures)>=2:
        return "T1078","Low","Two failed logins preceded this success for the same host and account. Confirm the user's identity and session before inferring misuse."
    reason = {
        "Failed login":"A failed login alone cannot distinguish typing errors from password guessing.",
        "Administrator group change":"The log does not say whether a member was added or removed.",
        "Unusual outbound transfer":"The log identifies neither stolen data nor a command and control channel.",
        "Unusual successful login":"An unusual login alone does not establish account misuse."
    }.get(activity,"No matching rule in this catalog.")
    return None,None,reason

def annotate(db, report):
    report.update(ruleset=RULESET,techniques=TECHNIQUES)
    for case in report["items"]:
        history = {}
        reviews = db.execute(text("""SELECT * FROM attack_reviews WHERE incident_id=:i
                                     ORDER BY id DESC"""),dict(i=case["id"])).mappings()
        for row in reviews:
            entry = dict(row)
            stamp = entry["created"]
            if hasattr(stamp,"astimezone"):
                entry["created"] = stamp.astimezone(timezone.utc).isoformat()
            history.setdefault(row.event_id,[]).append(entry)
        failures = []
        for event in case["events"]:
            key,confidence,why = suggest(event,failures)
            records = history.get(event["id"],[])
            event["attack"] = dict(suggestion=key,confidence=confidence,why=why,
                supporting=failures.copy() if key=="T1078" else [],history=records)
            if event["source"] in ("Windows","Wazuh") and event["activity"]=="Failed login":
                failures.append(event["id"])
    return report
