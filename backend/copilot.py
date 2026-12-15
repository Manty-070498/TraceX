"""Authenticated single-analyst conversations. Local answers use source records."""
import re
from typing import Literal
from .cloud_chat import reply,CREDENTIAL
from uuid import UUID,uuid4
from fastapi import APIRouter,HTTPException,Request
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import text
from sqlalchemy.orm import Session
from . import log_api
from .correlation import report
from .brief import brief

router=APIRouter(prefix="/api/copilot")

class Ask(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid")
    question:str=Field(min_length=1,max_length=2000)
    incident:int|None=Field(None,gt=0)
    thread:UUID|None=None
    mode:Literal["local","general","soc"]="local"

def local_answer(case,question):
    b=brief(case)
    q=question.casefold()
    if "risk" in q or "score" in q or "critical" in q:
        return f"{case['severity']} ({case['risk']}/100)\n"+"\n".join(
            f"Event #{e['id']} — {e['reason']}" for e in case["events"][:50])
    if "timeline" in q or "sequence" in q:
        return "\n".join(f"{e['time']}   {e['activity']} (event #{e['id']})" for e in case["events"][:50])
    if "next" in q or "investigat" in q or "remediat" in q:
        return "\n\n".join(f"{f['check']} (events {', '.join(map(str,f['ids'][:10]))})" for f in b["findings"])
    if "happened" in q or "summar" in q:
        return b["summary"]+"\n\n"+b["caveat"]
    return "Local mode supports incident summaries, risk scores, timelines and next steps. Choose a suggested question."

@router.get("/history")
def history():
    with log_api.database().connect() as db:
        return db.execute(text("""SELECT t.thread,t.incident,t.mode,t.question,t.created FROM copilot_turns t
            JOIN (SELECT thread,max(id) AS last_id FROM copilot_turns GROUP BY thread) x ON t.id=x.last_id
            ORDER BY t.id DESC LIMIT 50""")).mappings().all()

def require_thread(db,key):
    # Serialize deletion with a reply that finished after the chat was opened.
    lock=" FOR UPDATE" if db.dialect.name=="postgresql" else ""
    if db.execute(text("SELECT id FROM copilot_turns WHERE thread=:key ORDER BY id LIMIT 1"+lock),
                  {"key":key}).first() is None:
        raise HTTPException(410,"Chat no longer available. Start a new chat.")

@router.delete("/history/{thread}")
def delete_conversation(thread:UUID,request:Request):
    if request.headers.get("x-tracex-review")!="1":
        raise HTTPException(400,"Confirm deletion in Copilot.")
    with log_api.database().begin() as db:
        require_thread(db,str(thread))
        db.execute(text("DELETE FROM copilot_turns WHERE thread=:key"),{"key":str(thread)})
    return {"deleted":True}

@router.get("/history/{thread}")
def conversation(thread:UUID):
    with log_api.database().connect() as db:
        rows=db.execute(text("""SELECT question,answer,mode,incident,created FROM copilot_turns
            WHERE thread=:key ORDER BY id DESC LIMIT 100"""),dict(key=str(thread))).mappings().all()
        return list(reversed(rows))

@router.get("/cases")
def cases():
    with log_api.database().connect() as db:
        return db.execute(text("""SELECT i.id,i.title FROM incidents i JOIN correlations c
            ON i.id=c.incident_id WHERE c.active ORDER BY i.id DESC LIMIT 100""")).mappings().all()

@router.post("/ask")
def ask(body:Ask,request:Request):
    if request.headers.get("x-tracex-review")!="1":
        raise HTTPException(400,"Use Copilot")
    if chr(0) in body.question or CREDENTIAL.search(body.question):
        raise HTTPException(422,"Remove credentials from your question.")
    if (body.mode=="general") != (body.incident is None):
        raise HTTPException(422,"Check the incident selection.")
    key=str(body.thread or uuid4())
    with Session(log_api.database()) as db:
        turns=db.execute(text("""SELECT incident,question,answer,mode FROM copilot_turns
            WHERE thread=:key ORDER BY id DESC LIMIT 6"""),dict(key=key)).mappings().all()
        if body.thread and (not turns or turns[0].incident!=body.incident or turns[0].mode!=body.mode):
            raise HTTPException(409,"Start a new chat to switch incidents.")
        case=None
        if body.incident:
            items=report(db,0,body.incident)["items"]
            if not items:
                raise HTTPException(404,"Active incident unavailable")
            case=items[0]
    if body.mode=="local" and case:
        answer=local_answer(case,body.question)
    else:
        answer=reply(body.question,case,turns)
    values=dict(thread=key,question=body.question,answer=answer,incident=body.incident,mode=body.mode)
    with log_api.database().begin() as db:
        if body.thread:
            require_thread(db,key)
        db.execute(text("""INSERT INTO copilot_turns(thread,question,answer,incident,mode)
            VALUES (:thread,:question,:answer,:incident,:mode)"""),values)
    return values
