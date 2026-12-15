"""Frozen schema for revision 0001. Future revisions must leave this file unchanged."""
import sqlalchemy as sa
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

def pk():
    return sa.Column(sa.Integer, primary_key=True)

def ref(table):
    return sa.Column(sa.ForeignKey(table + ".id"), nullable=False, index=True)

def text():
    return sa.Column(sa.Text, nullable=False)

def timestamp():
    return sa.Column(sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())

class Source(Base):
    __tablename__ = "sources"
    id = pk()
    name = sa.Column(sa.Text, nullable=False, unique=True)

class Evidence(Base):
    __tablename__ = "evidence"
    id = pk()
    source_id = ref("sources")
    filename = text()
    collector = text()
    acquired_at = timestamp()
    sha256 = sa.Column(sa.String(64), nullable=False, index=True)
    payload = sa.Column(sa.LargeBinary, nullable=False)
    __table_args__ = (sa.CheckConstraint("length(sha256) = 64"),)

class Custody(Base):
    __tablename__ = "custody"
    id = pk()
    evidence_id = ref("evidence")
    actor = text()
    action = text()
    observed_hash = text()
    recorded_at = timestamp()
    __table_args__ = (sa.CheckConstraint("action IN ('collected','verified','mismatch','transferred')"),)

class Event(Base):
    __tablename__ = "events"
    id = pk()
    evidence_id = ref("evidence")
    row_number = sa.Column(sa.Integer, nullable=False)
    occurred_at = sa.Column(sa.DateTime(timezone=True), nullable=False, index=True)
    original_time = text()
    activity = text()
    host = sa.Column(sa.Text)
    account = sa.Column(sa.Text, index=True)
    ip = sa.Column(sa.Text, index=True)
    __table_args__ = (sa.UniqueConstraint("evidence_id","row_number"),
                      sa.CheckConstraint("row_number > 0"),sa.Index("ix_host_time","host","occurred_at"))

class Incident(Base):
    __tablename__ = "incidents"
    id = pk()
    title = text()
    created_at = timestamp()
    status = sa.Column(sa.Text, nullable=False, server_default="open")
    risk = sa.Column(sa.Integer)
    __table_args__ = (sa.CheckConstraint("risk BETWEEN 0 AND 100"),)

class IncidentEvent(Base):
    __tablename__ = "incident_events"
    incident_id = sa.Column(sa.ForeignKey("incidents.id"), primary_key=True)
    event_id = sa.Column(sa.ForeignKey("events.id"), primary_key=True, index=True)
    reason = text()
