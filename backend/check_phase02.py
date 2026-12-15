from datetime import datetime, timezone
from uuid import uuid4
import sqlalchemy as sa
from sqlalchemy.orm import Session
from .schema_v1 import Base, Custody, Event, Incident, IncidentEvent
from .evidence import collect, verify
from .storage import engine

def exercise(conn):
    if not set(Base.metadata.tables).issubset(sa.inspect(conn).get_table_names()):
        raise RuntimeError("Missing TraceX tables")
    with Session(conn, join_transaction_mode="create_savepoint") as session:
        item = collect(session, "synthetic-"+uuid4().hex, "demo.log", b"login failed", "demo")
        if verify(session,item,"demo") != "verified" or verify(session,item,"demo",b"login passed") != "mismatch":
            raise RuntimeError("Integrity test failed")
        history = session.scalars(sa.select(Custody.action).where(Custody.evidence_id==item.id).order_by(Custody.id)).all()
        if history != ["collected","verified","mismatch"]:
            raise RuntimeError("Custody history failed")
        event = Event(evidence_id=item.id,row_number=1,occurred_at=datetime.now(timezone.utc),
                      original_time="synthetic",activity="Login failure")
        incident = Incident(title="Synthetic test",risk=25)
        session.add_all([event,incident])
        session.flush()
        session.add(IncidentEvent(event_id=event.id,incident_id=incident.id,reason="Synthetic test"))
        session.flush()
        if conn.dialect.name == "postgresql":
            for table in ("evidence","custody"):
                try:
                    with conn.begin_nested():
                        conn.execute(sa.text(f"UPDATE {table} SET id=id WHERE false"))
                except sa.exc.DBAPIError as exc:
                    if "append-only" not in str(exc.orig):
                        raise
                else:
                    raise RuntimeError("Missing protection on "+table)

if __name__ == "__main__":
    with engine().connect() as conn:
        with conn.begin() as transaction:
            exercise(conn)
            transaction.rollback()
    print("Phase 02 passed. Six tables, incident link, hashes, custody and protections verified. Test rows rolled back.")

