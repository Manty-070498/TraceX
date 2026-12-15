import os
from pathlib import Path
import psycopg

ROOT = Path(__file__).resolve().parents[1]

def settings():
    password=os.getenv("TRACEX_PASSWORD")
    if not password:
        lines=(ROOT/".env").read_text(encoding="utf-8-sig").splitlines()
        password=next((s.partition("=")[2].strip() for s in lines if s.startswith("TRACEX_PASSWORD=")), "")
    if not password:
        raise ValueError("Missing TRACEX_PASSWORD")
    return dict(host=os.getenv("TRACEX_DB_HOST","127.0.0.1"),
                port=int(os.getenv("TRACEX_DB_PORT","55432")),dbname="tracex",user="tracex",password=password)

def check_database():
    with psycopg.connect(**settings(),connect_timeout=3,options="-c statement_timeout=2000") as db:
        return db.execute("SELECT 1").fetchone()==(1,)
