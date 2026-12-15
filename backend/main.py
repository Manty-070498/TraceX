from datetime import datetime, timezone
from fastapi import FastAPI, Response
from fastapi.staticfiles import StaticFiles
import psycopg
from .database import ROOT, check_database
from .access import protect

app = FastAPI(title="TraceX", version="1.0.0",docs_url=None,redoc_url=None)
app.middleware("http")(protect)

@app.get("/api/health", responses={503: {"description": "Database unavailable"}})
def health(response: Response):
    try:
        ready = check_database()
    except (psycopg.Error, OSError, ValueError):
        ready = False
    response.headers["Cache-Control"] = "no-store"
    response.status_code = 200 if ready else 503
    return {"api": "online", "database": "online" if ready else "unavailable",
            "checked": datetime.now(timezone.utc).isoformat()}

from .log_api import router
app.include_router(router)
from .copilot import router as copilot_router
app.include_router(copilot_router)

from .cases import router as cases_router
app.include_router(cases_router)

from .investigate import router as investigation_router
app.include_router(investigation_router)

from .security import router as security_router
app.include_router(security_router)

dist = ROOT / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True), name="dashboard")


