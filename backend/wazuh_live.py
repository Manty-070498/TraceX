"""Optional local Docker reader. Only runs ps and a fixed tail command."""
import argparse
import os
import json
import queue
import subprocess
import threading
from time import monotonic, sleep
from .feed import pulse
from .storage import engine
from sqlalchemy.exc import SQLAlchemyError

from fastapi import HTTPException
from .log_api import save
from .ingest import MAX_BYTES

def managers():
    output=subprocess.check_output(["docker","ps","--format","{{json .}}"],timeout=10)
    return [row["Names"] for row in map(json.loads,output.splitlines())
            if row["Image"].split("@")[0].split("/")[-1].split(":")[0]=="wazuh-manager"]

def batches(stream,tick=None):
    lines=queue.Queue(128)
    def pump():
        while True:
            line=stream.readline(MAX_BYTES+1)
            if not line:
                break
            if len(line)>MAX_BYTES:
                while line and not line.endswith(b"\n"):
                    line=stream.readline(MAX_BYTES+1)
                print("Oversize alert skipped",flush=True)
                continue
            if line.strip():
                lines.put(line)
    def read():
        try:
            pump()
        finally:
            lines.put(None)
    threading.Thread(target=read,daemon=True).start()
    while True:
        if tick:
            tick()
        try:
            first=lines.get(timeout=5)
        except queue.Empty:
            continue
        if first is None:
            return
        batch=bytearray(first)
        end=monotonic()+1
        for _ in range(99):
            try:
                line=lines.get(timeout=max(0,end-monotonic()))
            except queue.Empty:
                break
            if line is None:
                yield bytes(batch)
                return
            if len(batch)+len(line)>MAX_BYTES:
                yield bytes(batch)
                batch.clear()
            batch.extend(line)
        yield bytes(batch)

PATH="/var/ossec/logs/alerts/alerts.json"

def mounted():
    return os.getenv("TRACEX_READER_MODE")=="volume"

def select_manager(requested):
    if mounted():
        return os.environ["TRACEX_MANAGER"]
    found=managers()
    name=requested or (found[0] if len(found)==1 else None)
    if name not in found:
        raise ConnectionError("Manager unavailable or ambiguous")
    return name

def readable(name):
    if mounted():
        with open(PATH,"rb"):
            return
    subprocess.run(["docker","exec",name,"test","-r",PATH],check=True,timeout=6)

def stream(name,reconnect,update):
    readable(name)
    prefix=[] if mounted() else ["docker","exec",name]
    args=prefix+["tail","-n","50" if reconnect else "0","-F",PATH]
    proc=subprocess.Popen(args,stdout=subprocess.PIPE)
    last=monotonic()
    def tick():
        nonlocal last
        if proc.poll() is not None:
            return
        if monotonic()-last>=5:
            readable(name)
            update("connected","Reading alerts.json from read-only volume" if mounted() else "Reading alerts.json")
            last=monotonic()
    try:
        if proc.poll() is not None:
            raise ConnectionError("Reader exited")
        update("connected","Reading alerts.json from read-only volume" if mounted() else "Reading alerts.json")
        for batch in batches(proc.stdout,tick):
            # Keep this batch in memory if PostgreSQL temporarily stops responding.
            while True:
                try:
                    result=save("Wazuh","alerts.jsonl",batch,"local-docker:"+name)
                    break
                except HTTPException as exc:
                    if exc.status_code!=503:
                        raise
                    print("Database unavailable. Retrying pending batch.",flush=True)
                    sleep(5)
            print("Evidence",result["id"],"added",result["added"],"duplicates",result["duplicates"],
                  "rejected",result["rejected"],"replay",result["replay"],flush=True)
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        proc.stdout.close()
    raise ConnectionError("Stream ended")

def monitor(requested=None):
    name=requested or ""
    previous=None
    retry=1
    resumed=False
    with engine().connect().execution_options(isolation_level="AUTOCOMMIT") as lock:
        if not lock.exec_driver_sql("SELECT pg_try_advisory_lock(80311)").scalar():
            raise SystemExit("Another Phase 11 reader is already running.")
        def update(state,message):
            nonlocal previous,resumed,retry
            pulse(lock,name,state,message)
            if state!=previous:
                print(state,name,message,flush=True)
            previous=state
            if state=="connected":
                resumed=True
                retry=1
        try:
            while True:
                try:
                    name=select_manager(name or None)
                    stream(name,resumed,update)
                except (OSError,subprocess.SubprocessError):
                    update("reconnecting","Check Docker, manager selection and alert file access")
                    sleep(retry)
                    retry=min(10,retry*2)
        except KeyboardInterrupt:
            update("stopped","Stopped by operator")
        finally:
            lock.invalidate()

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--manager")
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    if args.check:
        try:
            found=managers()
            print("Running Wazuh managers:",found)
            for name in found:
                readable(name)
                print(name,"alerts.json readable")
        except (OSError,subprocess.SubprocessError):
            raise SystemExit("Docker or alert file unavailable. Check Docker Desktop and permissions.") from None
    else:
        try:
            if mounted():
                import signal
                signal.signal(signal.SIGTERM,signal.default_int_handler)
            monitor(args.manager)
        except SQLAlchemyError:
            raise SystemExit("Reader stopped. Verify PostgreSQL and migration 0006 before restarting.") from None
