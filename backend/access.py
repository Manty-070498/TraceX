"""Role-based loopback access control. Never print credentials."""
import base64
import os
import secrets
from pathlib import Path
from fastapi import Response
from .database import ROOT
from .security import audit, active_key, allowed, digest, ROLES
from starlette.concurrency import run_in_threadpool as worker

KEY=Path(os.getenv("TRACEX_KEY_FILE",str(ROOT/".tracex-key")))
HOSTS={"127.0.0.1:8001","localhost:8001"}

def password():
    token=KEY.read_text(encoding="ascii").strip()
    if len(token)<32:
        raise ValueError("Invalid local access key")
    return token

from time import monotonic
from collections import deque
from urllib.parse import parse_qs
from fastapi.responses import RedirectResponse, HTMLResponse

COOKIE="tracex_session"
LIFETIME=8*3600
sessions={}
failures=deque(maxlen=10)

def throttled(now):
    while failures and now-failures[0]>=60:
        failures.popleft()
    if len(failures)>=failures.maxlen:
        return Response("Too many unsuccessful sign-ins. Try again in one minute.",
                        status_code=429,headers={"Retry-After":"60"})


def login_page(error=False):
    html=(ROOT/"backend"/"login.html").read_text(encoding="utf8")
    return HTMLResponse(html.replace("<!--issue-->",'<p role="alert">Check your username and password.</p>' if error else ""),status_code=401 if error else 200)

async def handle(request,call_next,host):
    path=request.url.path
    if path=="/api/health":
        return await call_next(request)
    token=request.cookies.get(COOKIE,"")
    if path=="/logout" and request.method=="POST":
        old_session=sessions.pop(token,None)
        if old_session:
            await worker(audit,old_session[2],"Sign out",303)
        result=RedirectResponse("/login",303)
        result.delete_cookie(COOKIE)
        return result
    if path=="/login" and request.method=="GET":
        return login_page()
    try:
        key=password()
    except (OSError,ValueError):
        return Response("Access key unavailable",status_code=503)
    now=monotonic()
    if path=="/login" and request.method=="POST":
        if request.headers.get("origin")!="http://"+host:
            return Response(status_code=403)
        if request.headers.get("content-type","").split(";")[0]!="application/x-www-form-urlencoded":
            return Response(status_code=415)
        body=bytearray()
        async for chunk in request.stream():
            if len(body)+len(chunk)>2048:
                return Response(status_code=413)
            body.extend(chunk)
        form=parse_qs(body.decode("utf8","replace"))
        user=form.get("username",[""])[0]
        supplied=form.get("password",[""])[0]
        limit=throttled(monotonic())
        if limit is not None:
            return limit
        expected=digest(key) if user=="analyst" else await worker(active_key,user) if user in ROLES else None
        if not expected or not secrets.compare_digest(digest(supplied),expected):
            failures.append(monotonic())
            await worker(audit,user if user in ROLES else "unknown","Sign in",401)
            return login_page(True)
        await worker(audit,user,"Sign in",303)
        sessions.pop(token,None)
        for old,(expiry,_,_) in list(sessions.items()):
            if expiry<=now:
                sessions.pop(old,None)
        if len(sessions)>=32:
            sessions.pop(next(iter(sessions)))
        sid=secrets.token_urlsafe(32)
        sessions[sid]=(now+LIFETIME,expected,user)
        result=RedirectResponse("/",303)
        result.set_cookie(COOKIE,sid,max_age=LIFETIME,httponly=True,samesite="strict")
        return result
    if not token and request.headers.get("authorization"):
        limit=throttled(now)
        if limit is not None:
            return limit
    encoded=base64.b64encode(("analyst:"+key).encode()).decode()
    basic=secrets.compare_digest(request.headers.get("authorization","").encode(),("Basic "+encoded).encode())
    expiry,stored,user=sessions.get(token,(0,None,""))
    basic=basic and not token
    if basic:
        user="analyst"
    fingerprint=digest(key) if user=="analyst" else await worker(active_key,user) if expiry>now else None
    if not basic and not (expiry>now and stored==fingerprint):
        if not token and request.headers.get("authorization"):
            failures.append(now)
        if path=="/" and "text/html" in request.headers.get("accept",""):
            return RedirectResponse("/login",303)
        return Response("Sign in to TraceX",status_code=401)
    request.state.user=user
    request.state.role=ROLES[user]
    method=request.method
    action=method+" "+path if path.isascii() and len(path)<160 and all(c.isalnum() or c in "/.-_" for c in path) else method+" request"
    if not allowed(user,method,path):
        await worker(audit,user,"Denied "+method+" request",403)
        return Response("Access denied",status_code=403)
    response=await call_next(request)
    if method not in ("GET","HEAD") or path.endswith(".pdf") or path=="/api/admin/audit":
        if response.status_code in (404,405,422):
            action=method+" invalid request"
        await worker(audit,user,action,response.status_code)
    return response

async def protect(request,call_next):
    host=request.headers.get("host","").lower()
    if host not in HOSTS:
        return Response(status_code=400)
    if request.method not in ("GET","HEAD","OPTIONS") and request.headers.get("sec-fetch-site") in ("cross-site","same-site"):
        return Response(status_code=403)
    origin=request.headers.get("origin")
    if origin and origin!="http://"+host:
        return Response(status_code=403)
    response=await handle(request,call_next,host)
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
    response.headers["Cross-Origin-Resource-Policy"]="same-origin"
    # Preserve the Origin of same-origin login and logout form submissions.
    response.headers["Referrer-Policy"]="same-origin"
    response.headers["Cache-Control"]="no-store"
    response.headers["Content-Security-Policy"]="default-src 'self'; frame-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'"
    return response

if __name__=="__main__":
    if not KEY.exists():
        with KEY.open("x",encoding="ascii") as file:
            file.write(secrets.token_urlsafe(32))
    password()
    print("TraceX access ready. User: analyst. Copy the password locally with Get-Content .tracex-key | Set-Clipboard")
