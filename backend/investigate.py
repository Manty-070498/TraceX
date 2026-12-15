"""Read-only investigation of identities observed in imported events."""
from ipaddress import ip_address
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from . import log_api
from .correlation import severity

router = APIRouter()

class Search(BaseModel):
    kind: Literal["User","IP"]
    query: str = Field(default="",max_length=2048)
    selected: str | None = Field(default=None,max_length=2048)
    offset: int = Field(default=0,ge=0,le=2147483647)
    outcome: Literal["All","Failed","Successful"] = "All"

FAILED = "lower(e.activity)='failed login'"
SUCCESS = "lower(e.activity) IN ('successful login','unusual successful login')"

def assess(row):
    signals = {
        "Linked incident": row["incident_score"],
        "Wazuh severity": row["alert_score"],
        "Failed logins": min(60, row["failed"]*10),
    }
    score = max(signals.values())
    return dict(row,score=score,level=severity(score),signals=signals)

@router.post("/api/investigate")
def investigate(s: Search):
    col = "e.account" if s.kind=="User" else "e.ip"
    if any("\x00" in v for v in (s.selected or "",s.query)):
        raise HTTPException(422,"Invalid search")
    value = s.selected or s.query.strip()
    if s.kind=="IP":
        try:
            value = str(ip_address(value))
        except ValueError:
            pass
    pattern=value.replace("!","!!").replace("%","!%").replace("_","!_")
    args=dict(value=value,pattern="%"+pattern+"%",start=s.offset)
    where = f"{col}=:value" if s.selected else f"lower({col}) LIKE lower(:pattern) ESCAPE '!'"
    summary=f"""
        SELECT {col} AS identity,count(*) AS total,
          sum(CASE WHEN {FAILED} THEN 1 ELSE 0 END) AS failed,
          sum(CASE WHEN {SUCCESS} THEN 1 ELSE 0 END) AS successful,
          max(e.occurred_at) AS latest,
          coalesce(max(r.risk),0) AS incident_score,
          max(CASE w.severity WHEN 'Critical' THEN 80 WHEN 'High' THEN 60
              WHEN 'Medium' THEN 40 WHEN 'Low' THEN 10 ELSE 0 END) AS alert_score
        FROM events e LEFT JOIN wazuh_alerts w ON w.event_id=e.id
        LEFT JOIN (SELECT ie.event_id,max(i.risk) AS risk FROM incident_events ie
          JOIN incidents i ON i.id=ie.incident_id JOIN correlations c ON c.incident_id=i.id
          WHERE c.active GROUP BY ie.event_id) r ON r.event_id=e.id
        WHERE {where} AND {col}<>'' AND {col}<>'-' GROUP BY {col}
    """
    with log_api.database().connect() as db:
        if db.dialect.name=="postgresql":
            db=db.execution_options(isolation_level="REPEATABLE READ")
        def rows(sql):
            return db.execute(text(sql),args).mappings().all()
        if not s.selected:
            results=rows(f"""SELECT * FROM ({summary}) grouped
                ORDER BY CASE WHEN identity=:value THEN 0 ELSE 1 END,
                CASE WHEN incident_score>=60 OR alert_score>=60 OR failed>=6 THEN 0 ELSE 1 END,
                latest DESC,identity LIMIT 26 OFFSET :start""")
            return dict(items=[assess(r) for r in results[:25]],more=len(results)>25)
        found=rows(summary)
        if not found:
            raise HTTPException(404,"No matching events")
        incidents=rows(f"""SELECT DISTINCT i.id,i.title,i.risk,i.status FROM events e
            JOIN incident_events ie ON e.id=ie.event_id JOIN incidents i ON ie.incident_id=i.id
            JOIN correlations c ON c.incident_id=i.id WHERE {where} AND c.active ORDER BY i.id DESC""")
        related={}
        for key in ("host","account" if s.kind=="IP" else "ip"):
            related[key]=rows(f"""SELECT e.{key} AS name,count(*) AS total FROM events e
                WHERE {where} AND e.{key} IS NOT NULL AND e.{key} NOT IN ('','-')
                GROUP BY e.{key} ORDER BY total DESC,name""")
        if s.kind=="User":
            by_ip={}
            for row in rows(f"""SELECT e.ip,e.activity,count(*) AS total FROM events e
                    WHERE {where} AND e.ip IS NOT NULL AND e.ip NOT IN ('','-')
                    GROUP BY e.ip,e.activity ORDER BY min(e.occurred_at),e.activity"""):
                by_ip.setdefault(row["ip"],[]).append(dict(activity=row["activity"],total=row["total"]))
            related["ip"]=[dict(r,activities=by_ip[r["name"]]) for r in related["ip"]]
        outcome={"All":"1=1","Failed":FAILED,"Successful":SUCCESS}[s.outcome]
        events=rows(f"""SELECT e.id,e.activity,e.host,e.account,e.ip,e.occurred_at,
            e.evidence_id,e.row_number,f.filename,src.name AS source,w.severity,w.rule_id
            FROM events e JOIN evidence f ON f.id=e.evidence_id JOIN sources src ON src.id=f.source_id
            LEFT JOIN wazuh_alerts w ON w.event_id=e.id WHERE {where} AND {outcome}
            ORDER BY e.occurred_at DESC,e.id DESC LIMIT 26 OFFSET :start""")
        return dict(profile=assess(found[0]),incidents=incidents,related=related,events=events[:25],more=len(events)>25)

