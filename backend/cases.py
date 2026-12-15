from typing import Literal
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from . import log_api

router = APIRouter(prefix="/api/cases")
Level = Literal["Low", "Medium", "High", "Critical"]

class Change(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    version: int = Field(ge=0)
    owner: str = Field(max_length=80)
    priority: Level
    severity: Level
    state: Literal["Open", "Investigating", "Resolved", "Closed"]
    note: str = Field(default="", max_length=4000)
    attachment: int | None = Field(default=None, gt=0, le=2147483647)

@router.get("")
def queue():
    with log_api.database().connect() as db:
        rows = db.execute(text("""
            SELECT i.id,i.title,i.risk,h.version,h.state,h.owner,h.priority,h.severity,h.created
            FROM incidents i LEFT JOIN correlations c ON c.incident_id=i.id
            LEFT JOIN case_history h ON h.incident_id=i.id AND h.version=(SELECT max(v.version) FROM case_history v WHERE v.incident_id=i.id)
            WHERE c.active OR h.version IS NOT NULL
            ORDER BY h.created DESC NULLS LAST,i.id DESC
        """)).mappings().all()
        files = db.execute(text("SELECT id,filename FROM evidence ORDER BY id DESC")).mappings().all()
        return dict(items=rows, files=files)

@router.get("/{incident}")
def history(incident: int):
    with log_api.database().connect() as db:
        return db.execute(text("""
            SELECT h.*,e.filename,e.sha256 FROM case_history h
            LEFT JOIN evidence e ON h.attachment=e.id
            WHERE incident_id=:id ORDER BY version DESC
        """), {"id":incident}).mappings().all()

def validate(old, change):
    if change.version != (old["version"] if old else 0):
        raise HTTPException(409, "Case changed. Refresh before saving.")
    previous = old["state"] if old else None
    if previous == "Closed" and change.state != "Open":
        raise HTTPException(409, "Reopen the case first.")
    if change.state == "Closed" and previous != "Resolved":
        raise HTTPException(409, "Resolve the case before closing.")
    if not old and change.state not in ("Open","Investigating"):
        raise HTTPException(409, "Open a case first.")
    if previous != change.state and (previous == "Closed" or change.state in ("Resolved","Closed")) and not change.note:
        raise HTTPException(422, "Add a note explaining the decision.")
    if old and not change.note and not change.attachment and all(
        old[k] == getattr(change,k) for k in ("state","priority","severity","owner")
    ):
        raise HTTPException(422, "Make a change or add a note.")

@router.post("/{incident}", status_code=201)
def save(request:Request, incident: int, change: Change):
    with log_api.database().begin() as db:
        args = dict(id=incident,actor=request.state.user, **change.model_dump())
        if not db.execute(text("SELECT id FROM incidents WHERE id=:id"+(" FOR UPDATE" if db.dialect.name=="postgresql" else "")),args).scalar():
            raise HTTPException(404,"Incident unavailable.")
        old = db.execute(text("SELECT * FROM case_history WHERE incident_id=:id ORDER BY version DESC LIMIT 1"),args).mappings().first()
        validate(old,change)
        if not old and not db.execute(text("SELECT active FROM correlations WHERE incident_id=:id"),args).scalar():
            raise HTTPException(409,"Incident is no longer active.")
        if change.attachment:
            if not db.execute(text("SELECT sha256=encode(sha256(payload),'hex') FROM evidence WHERE id=:attachment"),args).scalar():
                raise HTTPException(422,"Evidence missing or integrity check failed.")
            if db.execute(text("SELECT 1 FROM case_history WHERE incident_id=:id AND attachment=:attachment"),args).scalar():
                raise HTTPException(409,"Evidence already attached.")
        db.execute(text("""INSERT INTO case_history
            (incident_id,version,owner,priority,severity,state,note,attachment,actor)
            VALUES (:id,:version + 1,:owner,:priority,:severity,:state,:note,:attachment,:actor)"""),args)
        args["status"] = change.state.lower() if change.state in ("Resolved","Closed") else "open"
        db.execute(text("UPDATE incidents SET status=:status WHERE id=:id"),args)
        return {"version":change.version+1}


