"""Read Wazuh manager JSON and indexer exports without interpreting log contents."""
import json
import re
import sqlalchemy as sa

FIELDS = ("manager","agent_id","alert_id","rule_id","description","severity","level")
alerts = sa.table("wazuh_alerts",sa.column("event_id",sa.Integer),
                  *(sa.column(k,sa.Integer if k=="level" else sa.Text) for k in FIELDS))

def rows(data,filename):
    if not filename.lower().endswith((".json",".ndjson",".jsonl")):
        raise ValueError("Use a Wazuh JSON or JSONL export")
    content=data.decode("utf-8-sig")
    try:
        root=json.loads(content)
    except (ValueError,RecursionError):
        for i,line in enumerate(content.splitlines(),1):
            if line.strip():
                try:
                    yield i,json.loads(line)
                except (ValueError,RecursionError):
                    yield i,None
        return
    if isinstance(root,dict) and isinstance(root.get("hits"),dict):
        root=root["hits"].get("hits")
    yield from enumerate(root if isinstance(root,list) else [root],1)

def obj(value):
    return value if isinstance(value,dict) else {}

def clean(value,required=False):
    if value is None:
        value=""
    if type(value) not in (int,str):
        raise ValueError("Invalid Wazuh field")
    s=str(value).strip()
    if (required and not s) or len(s)>2048 or chr(0) in s:
        raise ValueError("Missing or invalid Wazuh field")
    s.encode("utf-8")
    return s

def unpack(raw):
    if not isinstance(raw,dict):
        raise ValueError("Malformed Wazuh alert")
    a=obj(raw.get("_source",raw))
    rule,agent,data=map(obj,(a.get("rule"),a.get("agent"),a.get("data")))
    manager=clean(obj(a.get("manager")).get("name")) or "unknown"
    agent_id=clean(agent.get("id"),True)
    host=clean(agent.get("name")) or "agent-"+agent_id
    ident=clean(a.get("id") or raw.get("_id"),True)
    rid=clean(rule.get("id"),True)
    desc=clean(rule.get("description"),True)
    level=clean(rule.get("level"),True)
    if not re.fullmatch(r"(?:[0-9]|1[0-6])",level):
        raise ValueError("Invalid Wazuh rule level")
    level=int(level)
    severity="Critical" if level>=12 else "High" if level>=8 else "Medium" if level>=4 else "Low"
    win=obj(data.get("win"))
    fields=obj(win.get("eventdata"))
    code=clean(obj(win.get("system")).get("eventID"))
    user=clean(fields.get("targetUserName") or data.get("dstuser") or data.get("srcuser"))
    ip=clean(fields.get("ipAddress") or data.get("srcip"))
    stamp=clean(a.get("timestamp") or a.get("@timestamp"),True)
    original=stamp
    stamp=re.sub(r"([+-][0-9]{2})([0-9]{2})$",r"\1:\2",stamp)
    activity={"4625":"Failed login","4624":"Successful login"}.get(code,"Wazuh | "+desc[:2000])
    key=json.dumps([manager,agent_id,ident],ensure_ascii=False)
    normalized=dict(timestamp=stamp,activity=activity,host=host,account=user if user!="-" else "",
                    ip=ip if ip!="-" else "",record_id=key)
    meta=dict(original_time=original,manager=manager,agent_id=agent_id,alert_id=ident,rule_id=rid,description=desc,
              level=level,severity=severity)
    return normalized,meta

def enrich(db,items):
    by_id={e["id"]:e for e in items if e["source"]=="Wazuh"}
    if by_id:
        for row in db.execute(sa.select(alerts).where(alerts.c.event_id.in_(list(by_id)))).mappings():
            by_id[row.event_id]["wazuh"]=dict(row)
    return items
