from datetime import datetime, timezone
from sqlalchemy import text


def pulse(conn,manager,state,message):
    conn.execute(text("""INSERT INTO reader_status(id,manager,state,message,updated)
        VALUES (1,:name,:state,:message,CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET manager=excluded.manager,state=excluded.state,
        message=excluded.message,updated=excluded.updated"""),
        dict(name=manager,state=state,message=message))


def timestamp(value):
    if value is None:
        return None
    if isinstance(value,str):
        value=datetime.fromisoformat(value)
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def status(conn):
    row=conn.execute(text("SELECT manager,state,message,updated,CURRENT_TIMESTAMP AS now_at FROM reader_status WHERE id=1")).mappings().first()
    history=conn.execute(text("""SELECT count(*) AS total,max(f.acquired_at) AS received
        FROM wazuh_alerts w JOIN events e ON e.id=w.event_id
        JOIN evidence f ON f.id=e.evidence_id
        WHERE f.collector LIKE 'local-docker:%' AND f.filename='alerts.jsonl'""")).mappings().one()
    result=dict(state="unknown",manager=None,heartbeat=None,message="No Phase 11 heartbeat yet",
                total=history.total,received=timestamp(history.received))
    if row:
        updated=timestamp(row.updated)
        result.update(state=row.state,manager=row.manager,heartbeat=updated,message=row.message)
        if row.state!="stopped" and (timestamp(row.now_at)-updated).total_seconds()>25:
            result.update(state="stale",message="No heartbeat for over 25 seconds")
    return result
