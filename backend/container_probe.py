"""Preflight checks in a disposable container with no published ports."""
import os
import sys
from pathlib import Path
from .database import ROOT,check_database

def probe(role):
    if not check_database():
        raise SystemExit("Database not reachable")
    if role=="reader":
        path=Path("/var/ossec/logs/alerts/alerts.json")
        if not os.statvfs(path).f_flag & os.ST_RDONLY:
            raise SystemExit("Log mount must be read-only")
        with path.open("rb") as stream:
            stream.read(1)
        if Path("/var/run/docker.sock").exists():
            raise SystemExit("Unexpected Docker socket")
    else:
        if os.geteuid()==0:
            raise SystemExit("Refusing a root application process")
        from .access import password
        from .cloud_chat import credential
        from .check_phase10 import verify
        password()
        credential()
        if not (ROOT/"frontend/dist/index.html").exists():
            raise SystemExit("Frontend missing")
        verify(False)
        from .check_phase14 import verify as verify_dashboard
        verify_dashboard(False)
        from .check_phase15 import verify as verify_cases
        verify_cases(False)
        from .check_phase16 import verify as verify_search
        verify_search(False)
        from .check_phase17 import verify as verify_security
        verify_security(False)
    print(role,"container checks passed")

if __name__=="__main__":
    probe(sys.argv[1])



