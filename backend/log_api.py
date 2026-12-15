from datetime import timezone
from functools import lru_cache
from fastapi import Response, APIRouter, HTTPException, Request, Query
from starlette.concurrency import run_in_threadpool
from sqlalchemy import select, or_, text
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from .ingest import ingest, MAX_BYTES
from .schema_v1 import Event, Evidence, Source
from .storage import engine
from .brief import brief, highlights
from .local_ai import gate, readiness
from typing import Literal
from .wazuh import enrich, alerts
from .correlation import reconcile, report
from .attack import annotate, TECHNIQUES, RULESET
from pydantic import BaseModel, Field, ConfigDict

router = APIRouter()
database = lru_cache(maxsize=1)(engine)

def save(source, filename, data, actor):
    try:
        with Session(database()) as db, db.begin():
            result = ingest(db, source, filename, data, actor)
            if result["added"]:
                reconcile(db)
            return result
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    except SQLAlchemyError:
        raise HTTPException(503,"Import failed. Check PostgreSQL and migration 0002.") from None

@router.post("/api/imports")
async def upload(request:Request, source:str, filename:str=Query(max_length=255), actor:str=Query(max_length=100)):
    if request.headers.get("content-type") != "application/octet-stream":
        raise HTTPException(415,"Expected a binary file")
    data = bytearray()
    async for block in request.stream():
        if len(data)+len(block)>MAX_BYTES:
            raise HTTPException(413,"Maximum 2 MiB")
        data.extend(block)
    return await run_in_threadpool(save,source,filename,bytes(data),actor)

@router.get("/api/events")
def events(q:str=Query("",max_length=150), source:str="", offset:int=Query(0,ge=0)):
    stmt = select(Event,Source.name,Evidence.filename).select_from(Event).join(Evidence).join(Source).outerjoin(alerts,alerts.c.event_id==Event.id)
    if source:
        stmt = stmt.where(Source.name==source)
    if q:
        stmt = stmt.where(or_(*(col.icontains(q,autoescape=True) for col in
            (Event.activity,Event.account,Event.host,Event.ip,Evidence.filename,Source.name,alerts.c.agent_id,alerts.c.rule_id,alerts.c.description,alerts.c.alert_id))))
    try:
        with Session(database()) as db:
            order=(Event.occurred_at.desc(),Event.id.desc()) if source=="Wazuh" else (Event.occurred_at,Event.id)
            rows = db.execute(stmt.order_by(*order).limit(51).offset(offset)).all()
            items=[]
            for event,name,file in rows[:50]:
                when = event.occurred_at
                if when.tzinfo is None:
                    when = when.replace(tzinfo=timezone.utc)
                items.append(dict(id=event.id,source=name,filename=file,evidence=event.evidence_id,
                    row=event.row_number,original=event.original_time,time=when.astimezone(timezone.utc).isoformat(),
                    activity=event.activity,account=event.account,host=event.host,ip=event.ip))
            return dict(items=enrich(db,items),more=len(rows)>50)
    except SQLAlchemyError:
        raise HTTPException(503,"Event storage unavailable") from None

@router.get("/api/rejections")
def rejected():
    with Session(database()) as db:
        return db.execute(text("""SELECT evidence_id, row_number, reason, filename
            FROM import_rows JOIN evidence ON evidence_id=evidence.id WHERE reason IS NOT NULL
            ORDER BY evidence_id DESC,row_number LIMIT 50""")).mappings().all()


@router.get("/api/incidents")
def incidents(offset:int=Query(0,ge=0)):
    try:
        with Session(database()) as db:
            data=annotate(db,report(db,offset))
            for case in data["items"]:
                case["brief"]=brief(case)
            return data
    except SQLAlchemyError:
        raise HTTPException(503,"Check PostgreSQL and migration 0004") from None


class Review(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True,extra="forbid")
    analyst: str = Field(min_length=1,max_length=80)
    note: str = Field(min_length=1,max_length=800)
    technique: str
    previous: int = Field(ge=0)
    ruleset: str

@router.post("/api/incidents/{incident_id}/events/{event_id}/reviews",status_code=201)
def review(incident_id:int,event_id:int,body:Review):
    if body.technique not in (*TECHNIQUES,"unmapped","auto") or chr(0) in body.note+body.analyst:
        raise HTTPException(422,"Invalid review")
    params = dict(i=incident_id,e=event_id)
    try:
        with Session(database()) as db, db.begin():
            if db.get_bind().dialect.name=="postgresql":
                db.execute(text("SELECT pg_advisory_xact_lock(80303)"))
            if not db.scalar(text("""SELECT 1 FROM incident_events ie JOIN correlations c
                ON c.incident_id=ie.incident_id WHERE c.active AND ie.incident_id=:i AND ie.event_id=:e"""),params):
                raise HTTPException(404,"Event is not part of this active incident")
            latest = db.scalar(text("SELECT max(id) FROM attack_reviews WHERE incident_id=:i AND event_id=:e"),params)
            if (latest or 0)!=body.previous or body.ruleset!=RULESET:
                raise HTTPException(409,"Review changed. Refresh before saving.")
            entry = db.execute(text("""INSERT INTO attack_reviews
                (incident_id,event_id,analyst,note,technique,ruleset)
                VALUES (:i,:e,:analyst,:note,:technique,:ruleset) RETURNING *"""),
                dict(params,**body.model_dump(exclude={"previous"}))).mappings().one()
            return dict(entry)
    except SQLAlchemyError:
        raise HTTPException(503,"Review could not be saved") from None

@router.get("/api/ai/status")
def ai_status():
    return readiness()

@router.post("/api/incidents/{incident_id}/highlights")
def ai_highlights(incident_id:int,request:Request,goal:Literal["triage","identity","impact"]="triage"):
    if request.headers.get("x-tracex-review")!="1":
        raise HTTPException(400,"Use the incident review panel")
    with Session(database()) as db:
        items=report(db,0,incident_id)["items"]
    if not items:
        raise HTTPException(404,"Active incident not found")
    state=readiness()["state"]
    if state!="ready" or not gate.acquire(blocking=False):
        return dict(mode="offline",event_ids=[],reason="busy" if state=="ready" else state)
    try:
        chosen=highlights(brief(items[0]),goal)
    except TimeoutError:
        return dict(mode="offline",event_ids=[],reason="timeout")
    finally:
        gate.release()
    return dict(mode="ollama" if chosen else "offline",event_ids=chosen or [],
                reason=None if chosen else "invalid",goal=goal)

@router.get("/api/incidents/{incident_id}/report.pdf",response_class=Response)
def download_report(incident_id:int):
    from .pdf_report import snapshot,render
    case=snapshot(database(),incident_id)
    if case is None:
        raise HTTPException(404,"Active incident not found")
    return Response(render(case),media_type="application/pdf",headers={
        "Content-Disposition":f'attachment; filename="TraceX-Incident-{incident_id}.pdf"',
        "Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})


@router.get("/api/wazuh/status")
def wazuh_status():
    from .feed import status
    try:
        with database().connect() as conn:
            return status(conn)
    except SQLAlchemyError:
        raise HTTPException(503,"Reader status unavailable. Check migration 0006.") from None

@router.get("/api/deployment")
def deployment():
    import os
    from .cloud_chat import credential
    try:
        credential()
        configured=True
    except HTTPException:
        configured=False
    return {"deployment":os.getenv("TRACEX_DEPLOYMENT","native"),"groq_configured":configured}

@router.get("/api/overview")
def overview_data(hours:int=Query(default=6)):
    from .overview import overview
    if hours not in (1,6,24,168):
        raise HTTPException(422,"Unsupported time window")
    try:
        with database().connect() as conn:
            if conn.dialect.name=="postgresql":
                conn=conn.execution_options(isolation_level="REPEATABLE READ")
            return overview(conn,hours)
    except SQLAlchemyError:
        raise HTTPException(503,"Overview temporarily unavailable") from None

@router.get("/api/session")
def session_status(request:Request):
    return dict(authenticated=True,user=request.state.user,role=request.state.role)
