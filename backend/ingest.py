import csv
import io
import json
import re
from ipaddress import ip_address
import pandas as pd
from sqlalchemy import text, select
from .schema_v1 import Event, Evidence, Source
from .evidence import collect, digest

from . import wazuh
SOURCES = ("Windows", "PowerShell", "Network", "Wazuh")
MAX_BYTES = 2 * 1024 * 1024
MAX_ROWS = 5000

def records(data, filename):
    try:
        content = data.decode("utf-8-sig")
        if filename.lower().endswith(".csv"):
            reader = csv.DictReader(io.StringIO(content, newline=""), strict=True)
            if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
                raise ValueError("Empty or duplicate CSV headers")
            for i, row in enumerate(reader, 1):
                if i > MAX_ROWS:
                    raise ValueError("Maximum 5000 records")
                yield i, row
        elif filename.lower().endswith(".json"):
            rows = json.loads(content)
            if not isinstance(rows, list) or len(rows) > MAX_ROWS:
                raise ValueError("Expected a JSON array of up to 5000 records")
            yield from enumerate(rows, 1)
        else:
            raise ValueError("Select a CSV or JSON file")
    except (UnicodeError, csv.Error, json.JSONDecodeError, RecursionError):
        raise ValueError("Malformed CSV, JSON or UTF-8") from None

def normalize(row):
    if not isinstance(row, dict) or None in row:
        raise ValueError("Invalid record structure")
    def field(name):
        value = row.get(name)
        if value is None:
            return ""
        if not isinstance(value, str) or len(value)>2048 or chr(0) in value:
            raise ValueError("Invalid "+name)
        value.encode("utf-8")
        return value.strip()
    ts, activity, host, account, ip, key = map(field,
        ("timestamp","activity","host","account","ip","record_id"))
    if not activity:
        raise ValueError("Missing activity")
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}:[0-9]{2}(?:[.][0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})", ts) or ts.endswith("-00:00"):
        raise ValueError("Use ISO time with Z or a known UTC offset")
    try:
        when = pd.to_datetime(ts, format="ISO8601", utc=True).to_pydatetime()
    except (ValueError, OverflowError):
        raise ValueError("Invalid timestamp") from None
    if ip:
        try:
            ip = str(ip_address(ip))
        except ValueError:
            raise ValueError("Invalid IP address") from None
    return key, dict(occurred_at=when, original_time=ts, activity=activity,
                     host=host or None, account=account or None, ip=ip or None)

def ingest(db, source, filename, data, actor):
    if source not in SOURCES or not filename.strip() or not actor.strip() or chr(0) in filename+actor:
        raise ValueError("Invalid source, filename or collector")
    if len(data)>MAX_BYTES:
        raise ValueError("Maximum 2 MiB")
    checksum = digest(data)
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(80303)"))
    old = db.scalar(select(Evidence.id).join(Source).where(Source.name==source,
        Evidence.sha256==checksum, Evidence.id.in_(text("SELECT evidence_id FROM import_rows"))))
    if old:
        return dict(id=old,sha256=checksum,replay=True,added=0,duplicates=0,rejected=0,issues=[])
    item = collect(db,source,filename,data,actor)
    result = dict(id=item.id,sha256=checksum,replay=False,added=0,duplicates=0,rejected=0,issues=[])
    count = 0
    reader = wazuh.rows if source=="Wazuh" else records
    for count,row in reader(data,filename):
        if count>MAX_ROWS:
            raise ValueError("Maximum 5000 records")
        meta=None
        event_id = fingerprint = reason = None
        try:
            if source=="Wazuh":
                row,meta=wazuh.unpack(row)
            key, fields = normalize(row)
            if meta:
                fields["original_time"]=meta.pop("original_time")
        except ValueError as exc:
            reason = str(exc)
            result["rejected"] += 1
            if len(result["issues"])<10:
                result["issues"].append(f"Record {count}: {reason}")
        else:
            if key:
                fingerprint = digest(json.dumps([source,None if meta else fields["host"],key]).encode())
                event_id = db.scalar(text("SELECT event_id FROM import_rows WHERE fingerprint=:fp"), {"fp":fingerprint})
            if event_id:
                fingerprint = None
                result["duplicates"] += 1
            else:
                event = Event(evidence_id=item.id,row_number=count,**fields)
                db.add(event)
                db.flush()
                event_id = event.id
                if meta:
                    db.execute(wazuh.alerts.insert().values(event_id=event_id,**meta))
                result["added"] += 1
        db.execute(text("INSERT INTO import_rows (evidence_id,row_number,event_id,fingerprint,reason) VALUES (:e,:n,:v,:f,:r)"),
                   dict(e=item.id,n=count,v=event_id,f=fingerprint,r=reason))
    if not count:
        raise ValueError("No records found")
    return result
