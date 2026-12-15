import os
import psycopg
from .database import settings

def healthy():
    with psycopg.connect(**settings(),connect_timeout=4) as db:
        return bool(db.execute("""SELECT 1 FROM reader_status WHERE id=1 AND state='connected'
            AND manager=%s AND message LIKE '%%read-only volume%%'
            AND updated>CURRENT_TIMESTAMP-INTERVAL '25 seconds'""",
            (os.environ["TRACEX_MANAGER"],)).fetchone())

if __name__=="__main__":
    raise SystemExit(0 if healthy() else 1)
