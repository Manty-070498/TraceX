from hashlib import sha256
import re
import secrets
from typing import Literal
from fastapi import APIRouter, Request, HTTPException
from sqlalchemy import text
from . import log_api

router=APIRouter()
ROLES={"analyst":"Administrator","viewer":"Viewer","responder":"Responder"}

def digest(value):
    return sha256(value.encode()).hexdigest()

def active_key(user):
    with log_api.database().connect() as db:
        return db.execute(text("SELECT digest FROM role_keys WHERE username=:u"),{"u":user}).scalar()

def audit(actor,action,status):
    with log_api.database().begin() as db:
        db.execute(text("INSERT INTO audit_log(actor,action,status) VALUES (:a,:b,:c)"),
                   dict(a=actor,b=action,c=status))

def allowed(user,method,path):
    if user=="analyst":
        return True
    if method=="GET":
        return path in ("/","/api/session","/api/health","/api/events","/api/overview",
            "/api/incidents","/api/rejections","/api/wazuh/status","/api/ai/status",
            "/api/notifications","/api/cases") or path.startswith("/assets/") or bool(
            re.fullmatch(r"/api/(cases/[0-9]+|incidents/[0-9]+/report\.pdf)",path))
    return method=="POST" and (path in ("/api/investigate","/api/notifications/read") or
        (user=="responder" and bool(re.fullmatch(r"/api/cases/[0-9]+",path))))

@router.get("/api/admin/access")
def access():
    return {u:bool(active_key(u)) for u in ("viewer","responder")}

@router.post("/api/admin/access/{user}/{operation}")
def change(user:Literal["viewer","responder"],operation:Literal["rotate","disable"]):
    token=secrets.token_urlsafe(32) if operation=="rotate" else None
    with log_api.database().begin() as db:
        db.execute(text("DELETE FROM role_keys WHERE username=:u"),dict(u=user))
        if token:
            db.execute(text("INSERT INTO role_keys VALUES (:u,:d)"),dict(u=user,d=digest(token)))
    return {"password":token}

@router.get("/api/admin/audit")
def recent():
    with log_api.database().connect() as db:
        return db.execute(text("SELECT * FROM audit_log ORDER BY id DESC LIMIT 100")).mappings().all()

NOTICES="""
    SELECT 'incident-' || i.id AS notice,i.title AS title,
        CASE WHEN i.risk>=80 THEN 'Critical' ELSE 'High' END AS severity,
        i.created_at AS stamp,'Incidents' AS target FROM incidents i
        JOIN correlations c ON i.id=c.incident_id WHERE c.active AND i.status='open' AND i.risk>=60
    UNION ALL
    SELECT 'alert-' || e.id,w.description,w.severity,e.occurred_at,'Security events'
        FROM wazuh_alerts w JOIN events e ON e.id=w.event_id WHERE w.level>=8
    UNION ALL
    SELECT 'case-' || h.incident_id || '-' || h.version,
        'Case #' || h.incident_id || ' · ' || h.state,h.severity,h.created,'Cases'
        FROM case_history h
"""

@router.get("/api/notifications")
def notices(request:Request):
    with log_api.database().connect() as db:
        rows=db.execute(text(f"""SELECT n.*,r.notice IS NOT NULL AS seen,
            count(*) FILTER (WHERE r.notice IS NULL) OVER () AS unread
            FROM ({NOTICES}) n LEFT JOIN notice_reads r ON r.notice=n.notice AND r.username=:u
            ORDER BY seen,stamp DESC,n.notice LIMIT 50"""),dict(u=request.state.user)).mappings().all()
        return dict(items=rows,unread=rows[0]["unread"] if rows else 0)

@router.post("/api/notifications/read")
def mark(request:Request,notice:str):
    with log_api.database().begin() as db:
        if not db.execute(text(f"SELECT 1 FROM ({NOTICES}) n WHERE n.notice=:n"),dict(n=notice)).scalar():
            raise HTTPException(404,"Notification unavailable")
        db.execute(text("""INSERT INTO notice_reads(username,notice) VALUES (:u,:n)
            ON CONFLICT(username,notice) DO NOTHING"""),dict(u=request.state.user,n=notice))
    return {"seen":True}

