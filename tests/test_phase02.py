import sqlalchemy as sa
from alembic import command
from alembic.config import Config
from backend.check_phase02 import exercise

def test_migration_and_integrity():
    db = sa.create_engine("sqlite://")
    with db.begin() as conn:
        conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        cfg = Config("alembic.ini")
        cfg.attributes["connection"] = conn
        command.upgrade(cfg,"head")
        command.upgrade(cfg,"head")
        exercise(conn)
        assert conn.exec_driver_sql("SELECT count(*) FROM evidence").scalar() == 0
