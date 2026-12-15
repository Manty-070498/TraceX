"""Local evidence collection and verification. Actors are self-reported."""
import argparse
import hashlib
from pathlib import Path
from sqlalchemy import select
from sqlalchemy.orm import Session
from .schema_v1 import Source, Evidence, Custody
from .storage import engine

def digest(data):
    return hashlib.sha256(data).hexdigest()

def record(session, item, actor, action, observed):
    if not actor.strip():
        raise ValueError("Actor required")
    session.add(Custody(evidence_id=item.id, actor=actor, action=action, observed_hash=observed))
    session.flush()

def collect(session, source, name, data, actor):
    if not source.strip():
        raise ValueError("Source required")
    checksum = digest(data)
    origin = session.scalar(select(Source).where(Source.name == source))
    if origin is None:
        origin = Source(name=source)
        session.add(origin)
        session.flush()
    item = Evidence(source_id=origin.id, filename=name, collector=actor,
                    payload=data, sha256=checksum)
    session.add(item)
    session.flush()
    record(session, item, actor, "collected", checksum)
    return item

def verify(session, item, actor, candidate=None):
    observed = digest(item.payload if candidate is None else candidate)
    result = "verified" if observed == item.sha256 else "mismatch"
    record(session, item, actor, result, observed)
    return result

def main():
    parser = argparse.ArgumentParser()
    actions = parser.add_subparsers(dest="action", required=True)
    add = actions.add_parser("collect")
    add.add_argument("source")
    add.add_argument("file", type=Path)
    add.add_argument("actor")
    check = actions.add_parser("verify")
    check.add_argument("id", type=int)
    check.add_argument("actor")
    check.add_argument("--file", type=Path)
    actions.add_parser("history").add_argument("id", type=int)
    args = parser.parse_args()
    result = "ok"
    with Session(engine()) as session, session.begin():
        if args.action == "collect":
            item = collect(session, args.source, args.file.name, args.file.read_bytes(), args.actor)
            print("Evidence ID", item.id, "SHA-256", item.sha256)
        else:
            item = session.get(Evidence, args.id)
            if item is None:
                parser.error("Unknown evidence ID")
            if args.action == "verify":
                result = verify(session, item, args.actor, args.file.read_bytes() if args.file else None)
                print(result)
            else:
                for row in session.scalars(select(Custody).where(Custody.evidence_id == item.id).order_by(Custody.id)):
                    print(row.recorded_at, row.actor, row.action, row.observed_hash)
    return int(result == "mismatch")

if __name__ == "__main__":
    raise SystemExit(main())
