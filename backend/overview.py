"""The overview uses import time. The investigation timeline uses source time."""
from datetime import datetime,timezone
from sqlalchemy import text
from .feed import status,timestamp

def overview(conn,hours):
    now=datetime.now(timezone.utc)
    step={1:120,6:600,24:1800,168:14400}[hours]
    end=int(now.timestamp())//step*step+step
    start=end-hours*3600
    bins=[0]*((end-start)//step)
    epoch="CAST(strftime('%s',f.acquired_at) AS INTEGER)" if conn.dialect.name=="sqlite" else "floor(extract(epoch from f.acquired_at))::bigint"
    for slot,n in conn.execute(text(f"""SELECT ({epoch} - :start) / :step AS slot, count(*)
        FROM evidence f JOIN events e ON e.evidence_id=f.id
        WHERE {epoch}>=:start AND {epoch}<:end GROUP BY 1"""),dict(start=start,end=end,step=step)):
        bins[int(slot)]=n
    totals=conn.execute(text("""SELECT count(*) AS events,count(distinct host) AS hosts,
        count(distinct evidence_id) AS files FROM events""")).mappings().one()
    cases=conn.execute(text("""SELECT count(*) AS opened,
        count(CASE WHEN i.risk>=80 THEN 1 END) AS critical FROM incidents i
        JOIN correlations c ON i.id=c.incident_id WHERE c.active AND i.status='open'""")).mappings().one()
    dist=dict(conn.execute(text("SELECT severity,count(*) FROM wazuh_alerts GROUP BY severity")).all())
    latest=[]
    for row in conn.execute(text("""SELECT e.id,e.activity,e.host,e.account,e.ip,e.occurred_at,
        e.row_number,f.id AS evidence,f.filename,f.acquired_at,s.name AS source,
        w.severity,w.rule_id,w.agent_id,w.description
        FROM events e JOIN evidence f ON f.id=e.evidence_id JOIN sources s ON s.id=f.source_id
        LEFT JOIN wazuh_alerts w ON w.event_id=e.id
        ORDER BY f.acquired_at DESC,e.id DESC LIMIT 12""")).mappings():
        item=dict(row)
        for field in ("occurred_at","acquired_at"):
            item[field]=timestamp(item[field])
        latest.append(item)
    return dict(**totals,**cases,distribution=dist,latest=latest,reader=status(conn),
                trend=dict(start=start,step=step,counts=bins),updated=now)
