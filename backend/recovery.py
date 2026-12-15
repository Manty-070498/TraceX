"""TraceX 0009 logical backup. Restore only into a newly created, isolated schema."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4
from zipfile import ZipFile, ZIP_DEFLATED
from alembic import command
from alembic.config import Config
from .storage import engine
from .database import ROOT

TABLES=("sources","evidence","custody","events","incidents","incident_events",
        "import_rows","correlations","attack_reviews","wazuh_alerts")
SEQUENCES=("sources","evidence","custody","events","incidents","attack_reviews")
LEGACY=TABLES
TABLES=TABLES+("copilot_turns",)
SEQUENCES=SEQUENCES+("copilot_turns",)
V7=TABLES
TABLES+=("case_history",)
V8=TABLES
TABLES+=("role_keys","notice_reads","audit_log")
SEQUENCES+=("audit_log",)
VERSION="0009"

def backup():
    directory=ROOT/"backups"
    directory.mkdir(exist_ok=True)
    path=directory/("TraceX-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")+".zip")
    with engine().connect().execution_options(isolation_level="REPEATABLE READ") as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        if conn.exec_driver_sql("SELECT version_num FROM alembic_version").scalar()!=VERSION:
            raise ValueError("Unexpected schema revision")
        with ZipFile(path,"x",ZIP_DEFLATED) as archive, conn.connection.driver_connection.cursor() as cur:
            manifest={"revision":VERSION,"tables":{}}
            for name in TABLES:
                h=sha256()
                with archive.open(name,"w",force_zip64=True) as out, cur.copy(f"COPY {name} TO STDOUT") as cp:
                    for block in cp:
                        h.update(block)
                        out.write(block)
                manifest["tables"][name]=[cur.rowcount,h.hexdigest()]
            archive.writestr("manifest.json",json.dumps(manifest))
    return path

def restore(path,keep=False):
    schema="recovery_"+uuid4().hex
    with ZipFile(path) as archive, engine().connect() as conn:
        manifest=json.loads(archive.read("manifest.json"))
        tables=TABLES if manifest["revision"]==VERSION else V8 if manifest["revision"]=="0008" else V7 if manifest["revision"]=="0007" else LEGACY
        if manifest["revision"] not in ("0005","0006","0007","0008",VERSION) or set(manifest["tables"])!=set(tables):
            raise ValueError("Unexpected backup format")
        conn.exec_driver_sql(f"CREATE SCHEMA {schema}")
        conn.exec_driver_sql(f"SET LOCAL search_path TO {schema}")
        cfg=Config(str(ROOT/"alembic.ini"))
        cfg.attributes["connection"]=conn
        command.upgrade(cfg,VERSION)
        total=0
        with conn.connection.driver_connection.cursor() as cur:
            for name in tables:
                h=sha256()
                with archive.open(name) as src, cur.copy(f"COPY {schema}.{name} FROM STDIN") as cp:
                    while block:=src.read(65536):
                        h.update(block)
                        cp.write(block)
                if [cur.rowcount,h.hexdigest()]!=manifest["tables"][name]:
                    raise ValueError("Restore mismatch for "+name)
                total+=cur.rowcount
                if name in SEQUENCES:
                    cur.execute(f"""SELECT setval(pg_get_serial_sequence('{schema}.{name}','id'),
                        COALESCE(max(id),1),count(*)>0) FROM {schema}.{name}""")
            cur.execute(f"SELECT count(*) FROM {schema}.evidence WHERE encode(sha256(payload),'hex')<>sha256")
            if cur.fetchone()[0]:
                raise ValueError("Evidence hash mismatch")
        if keep:
            conn.commit()
            print("Restored into new schema",schema)
        else:
            conn.rollback()
        print("Verified",len(tables),"tables and",total,"records. Production tables unchanged.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--restore-copy",type=Path)
    args=parser.parse_args()
    if args.restore_copy:
        restore(args.restore_copy,True)
    else:
        path=backup()
        print(path)
        restore(path)
