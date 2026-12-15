"""Phase 13 deployment for the existing TraceX lab. Never remove or recreate volumes."""
import argparse
import json
import os
import re
import socket
import subprocess
import sys
from .database import ROOT

COMPOSE=["docker","compose","-f","compose.yaml","-f","compose.app.yaml","-f","compose.live.yaml"]
LOG_DIR="/var/ossec/logs"
LOG=LOG_DIR+"/alerts/alerts.json"

def run(*args,capture=False,env=None):
    result=subprocess.run(args,cwd=ROOT,check=True,env=env,stdout=subprocess.PIPE if capture else None)
    return result.stdout.decode().strip() if capture else ""

def volume_for(mounts):
    options=[m["Name"] for m in mounts if m.get("Destination")==LOG_DIR and
             m.get("Type")=="volume" and m.get("Name")]
    if len(options)!=1 or any(m["Destination"] in [LOG_DIR+"/alerts",LOG] for m in mounts):
        raise SystemExit("Expected a named volume at /var/ossec/logs. No manager configuration was changed.")
    return options[0]

def discover(name):
    from .wazuh_live import managers
    found=managers()
    if not name and len(found)==1:
        name=found[0]
    if name not in found:
        raise SystemExit("Choose a running manager with -Manager NAME. Available: "+str(found))
    mounts=json.loads(run("docker","inspect","--format","{{json .Mounts}}",name,capture=True))
    volume=volume_for(mounts)
    group=run("docker","exec",name,"stat","-c","%g",LOG,capture=True)
    if not re.fullmatch(r"[0-9]+",group):
        raise SystemExit("Cannot verify alert-file group.")
    return name,volume,group

def configuration(name,volume,group):
    from .cloud_chat import credential
    from .database import settings
    import tempfile
    from fastapi import HTTPException
    try:
        value=credential().encode("ascii")
    except HTTPException as exc:
        raise SystemExit(exc.detail) from None
    destination=ROOT/".tracex-groq"
    if destination.is_symlink():
        raise SystemExit("Refusing a linked secret file")
    if not destination.exists() or destination.read_bytes()!=value:
        with tempfile.NamedTemporaryFile(dir=ROOT,prefix=".tracex-groq-",delete=False) as temp:
            temp.write(value)
        try:
            os.replace(temp.name,destination)
        finally:
            if os.path.exists(temp.name):
                os.unlink(temp.name)
    env=dict(os.environ,TRACEX_MANAGER=name,TRACEX_LOG_VOLUME=volume,
             TRACEX_LOG_GID=group,TRACEX_PASSWORD=settings()["password"])
    env.pop("GROQ_API_KEY",None)
    return env

def verify():
    from .check_phase10 import verify as smoke,client,require
    from .access import password
    smoke(True)
    with client(True) as c:
        c.auth=("analyst",password())
        state=c.get("/api/deployment").raise_for_status().json()
        require(state=={"deployment":"phase13","groq_configured":True},"Check deployment and Groq secret")
        c.get("/api/copilot/history").raise_for_status()
        feed=c.get("/api/wazuh/status").raise_for_status().json()
        require(feed["state"]=="connected" and "read-only volume" in feed["message"],"Check reader heartbeat")
        print("Reader connected to",feed["manager"],"| stored alerts",feed["total"])
        print("Copilot history and Groq configuration verified. No chat sent.")

def port_free():
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1",8001))
            return True
        except OSError:
            return False

def launch(args):
    run("docker","version","--format","{{.Server.Version}}")
    if args.action=="stop":
        # Stop only containers carrying the TraceX project and service labels.
        for service in ("reader","app"):
            ids=run("docker","ps","--filter","label=com.docker.compose.project=tracex",
                    "--filter","label=com.docker.compose.service="+service,
                    "--filter","label=com.docker.compose.oneoff=False","-q",capture=True).split()
            for cid in ids:
                run("docker","stop",cid)
        return
    name,volume,group=discover(args.manager)
    env=configuration(name,volume,group)
    def compose(*params,capture=False):
        return run(*COMPOSE,*params,env=env,capture=capture)
    cfg=json.loads(compose("config","--format","json",capture=True))
    services=cfg["services"]
    app,reader=services["app"],services["reader"]
    mounts=reader.get("volumes",[])
    if (len(mounts)!=1 or not mounts[0].get("read_only") or mounts[0]["target"]!=LOG_DIR
            or reader.get("ports") or not reader.get("read_only") or not app.get("read_only")
            or set(k["source"] for k in app["secrets"])!={"access","groq"}
            or any(key in reader.get("environment",{}) for key in ("GROQ_API_KEY","TRACEX_GROQ_FILE"))
            or len(app["ports"])!=1 or app["ports"][0]["host_ip"]!="127.0.0.1"
            or str(app["ports"][0]["published"])!="8001"):
        raise SystemExit("Unexpected Compose configuration. Check mounts, credentials and published ports.")
    if args.action=="verify":
        compose("ps")
        verify()
        compose("exec","-T","app","python","-m","backend.check_copilot")
        return
    if not (ROOT/".tracex-key").is_file():
        raise SystemExit("Missing dashboard key. Restore it before deployment.")
    if args.action!="start":
        compose("build","app")
    elif not run("docker","image","ls","-q","tracex-local:phase13",capture=True):
        raise SystemExit("Run -Prepare first.")
    # Reuse the existing PostgreSQL container without replacing it or touching other stacks.
    compose("up","-d","--no-recreate","--wait","db")
    db_id=compose("ps","-q","db",capture=True)
    if not db_id:
        raise SystemExit("Database container not found")
    run(sys.executable,"-m","alembic","upgrade","head")
    run(sys.executable,"-m","backend.recovery")
    compose("run","--rm","--no-deps","-T","app","python","-m","backend.container_probe","app")
    compose("run","--rm","--no-deps","-T","reader","python","-m","backend.container_probe","reader")
    if args.action=="prepare":
        print("Preparation passed. Stop the native TraceX terminal, then use .\\Phase-13-Docker-Deployment.ps1 -Start")
        return
    app_id=compose("ps","-q","app",capture=True)
    if not app_id and not port_free():
        raise SystemExit("Port 8001 occupied. Stop the old TraceX terminal with Ctrl+C, then use .\\Phase-13-Docker-Deployment.ps1 -Start")
    run("docker","update","--restart","unless-stopped",db_id,capture=True)
    compose("up","-d","--no-deps","--no-build","--wait","--wait-timeout","150","app")
    compose("up","-d","--no-deps","--no-build","--wait","--wait-timeout","150","reader")
    verify()
    print("TraceX ready at http://127.0.0.1:8001/")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("deploy","prepare","start","verify","stop"))
    parser.add_argument("--manager")
    try:
        launch(parser.parse_args())
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"Deployment command failed ({exc.returncode}). Check Docker Desktop and the error above.") from None
