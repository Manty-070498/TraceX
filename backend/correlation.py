"""TraceX v1. Rules apply to normalized activity labels, not raw event IDs."""
from collections import defaultdict
from .wazuh import alerts, enrich
from datetime import timedelta, timezone
import os
from sqlalchemy import select, text, delete
from .schema_v1 import Event, Evidence, Source, Incident, IncidentEvent

RULES = {
    ("Wazuh","Failed login"): ("failure",15),
    ("Wazuh","Successful login"): ("login",20),
    ("Windows", "Failed login"): ("failure", 15),
    ("Windows", "Unusual successful login"): ("login", 20),
    ("PowerShell", "Suspicious PowerShell activity"): ("script", 20),
    ("Windows", "Administrator group change"): ("admin", 25),
    ("Network", "Unusual outbound transfer"): ("transfer", 20),
}

def window():
    minutes = int(os.getenv("TRACEX_WINDOW_MINUTES", "15"))
    if not 1 <= minutes <= 1440:
        raise ValueError("TRACEX_WINDOW_MINUTES must be 1 to 1440")
    return minutes

def severity(score):
    return "Critical" if score >= 80 else "High" if score >= 60 else "Medium" if score >= 40 else "Low"

def candidates(rows, minutes):
    groups = defaultdict(list)
    for event, source, manager, agent_id in rows:
        rule = RULES.get((source, event.activity))
        if rule and event.host and event.account:
            groups[event.host,event.account,manager,agent_id].append((event,*rule))
    limit = timedelta(minutes=minutes)
    for group in groups.values():
        group.sort(key=lambda x: (x[0].occurred_at, x[0].id))
        failures = []
        for i, (login,kind,weight) in enumerate(group):
            if kind == "failure":
                failures.append(group[i])
                continue
            if kind != "login":
                continue
            before = [r for r in failures if timedelta(0) < login.occurred_at-r[0].occurred_at <= limit]
            failures = []
            linked = before[-2:] if len(before)>=2 else []
            linked.append(group[i])
            end = linked[0][0].occurred_at + limit
            for j in range(i+1,len(group)):
                event,stage,points = group[j]
                if event.occurred_at > end or stage=="login":
                    break
                if stage!="failure" and event.occurred_at > login.occurred_at:
                    linked.append(group[j])
            if len(linked)<2:
                continue
            seen = set()
            links = []
            for pos,(event,stage,points) in enumerate(linked):
                if stage=="failure" and pos==0:
                    points, reason = 0,"First failed login"
                elif stage in seen:
                    points, reason = 0,"Repeated signal, already scored"
                else:
                    seen.add(stage)
                    reason = {"failure":"Two failures before login","login":"Unusual login",
                              "script":"PowerShell after login","admin":"Privilege change after login",
                              "transfer":"Outbound transfer after login"}[stage]
                if stage=="login" and event.activity=="Successful login":
                    reason="Successful login after two failures"
                links.append((event.id,points,reason))
            yield login, links

def reconcile(db):
    minutes = window()
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(80303)"))
    existing = dict(db.execute(text("SELECT login_id,incident_id FROM correlations")).all())
    rows = db.execute(select(Event, Source.name, alerts.c.manager, alerts.c.agent_id).select_from(Event).join(Evidence).join(Source).outerjoin(alerts,alerts.c.event_id==Event.id)
                      .where(Event.activity.in_([a for _,a in RULES])))
    active = set()
    for login, links in candidates(rows,minutes):
        active.add(login.id)
        score = sum(points for _,points,_ in links)
        params = dict(login=login.id,minutes=minutes)
        if login.id in existing:
            incident = db.get(Incident,existing[login.id])
            db.execute(text("UPDATE correlations SET minutes=:minutes, active=true WHERE login_id=:login"),params)
            db.execute(delete(IncidentEvent).where(IncidentEvent.incident_id==incident.id))
        else:
            incident = Incident(title=f"Unusual login on {login.host} / {login.account}")
            db.add(incident)
            db.flush()
            db.execute(text("INSERT INTO correlations(login_id,incident_id,minutes,active) VALUES (:login,:id,:minutes,true)"),
                       dict(params,id=incident.id))
        incident.risk = score
        for event_id,points,reason in links:
            db.add(IncidentEvent(incident_id=incident.id,event_id=event_id,reason=f"+{points} {reason}"))
    for key in existing.keys()-active:
        db.execute(text("UPDATE correlations SET active=false WHERE login_id=:key"),dict(key=key))
    db.flush()
    return len(active)

def report(db, offset, incident_id=None):
    cases = db.execute(text("""SELECT i.id,i.title,i.risk,i.status,c.minutes,e.host,e.account
        FROM correlations c JOIN incidents i ON i.id=c.incident_id JOIN events e ON e.id=c.login_id
        WHERE c.active AND (:all_cases OR i.id=:case_id) ORDER BY i.risk DESC,e.occurred_at DESC,i.id DESC LIMIT 21 OFFSET :offset"""),
        dict(offset=offset,all_cases=incident_id is None,case_id=incident_id or 0)).mappings().all()
    result = []
    for case in cases[:20]:
        stmt = (select(Event,IncidentEvent.reason,Source.name,Evidence.filename,Evidence.sha256)
                .select_from(Event).join(IncidentEvent).join(Evidence,Event.evidence_id==Evidence.id).join(Source)
                .where(IncidentEvent.incident_id==case.id).order_by(Event.occurred_at,Event.id))
        events = []
        for event,reason,source,file,checksum in db.execute(stmt):
            when = event.occurred_at
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
            events.append(dict(id=event.id,time=when.astimezone(timezone.utc).isoformat(),
                               activity=event.activity,source=source,ip=event.ip,reason=reason,
                               evidence=event.evidence_id,file=file,sha256=checksum,original=event.original_time,row=event.row_number))
        result.append(dict(case,severity=severity(case.risk),events=enrich(db,events)))
    return dict(items=result,more=len(cases)>20,minutes=window())


