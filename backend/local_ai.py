"""Local-only model readiness. No prompts or logs are sent by the status check."""
import ctypes
import sys
from threading import Lock
import httpx
from .brief import local_model

BASE="http://127.0.0.1:11434"
MIN_MIB=1280
gate=Lock()

def memory_stats():
    if sys.platform!="win32":
        return None,None
    class Memory(ctypes.Structure):
        _fields_=[("length",ctypes.c_uint32),("load",ctypes.c_uint32),
                  ("physical",ctypes.c_uint64),("available",ctypes.c_uint64),
                  ("rest",ctypes.c_uint64*5)]
    memory=Memory()
    memory.length=ctypes.sizeof(memory)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
        return memory.available//1048576,memory.rest[1]//1048576
    return None,None

def available_mib():
    return memory_stats()[0]

def required_mib(model,size,commit):
    if model=="qwen2.5:0.5b" and isinstance(size,int) and 0<size<=400000000 and commit is not None and commit>=3072:
        return 640
    return MIN_MIB

def readiness():
    model=local_model()
    memory=available_mib()
    result=dict(model=model or None,free_mib=memory,minimum_mib=MIN_MIB)
    if not model:
        return dict(result,state="disabled")
    try:
        response=httpx.get(BASE+"/api/tags",trust_env=False,timeout=2)
        response.raise_for_status()
        models=response.json()["models"]
        if not isinstance(models,list):
            raise ValueError()
        match=next((m for m in models if isinstance(m,dict) and model in (m.get("name"),m.get("model"))),None)
    except (httpx.HTTPError,TypeError,ValueError,KeyError):
        return dict(result,state="offline")
    if not match or match.get("remote_host") or match.get("remote_model"):
        return dict(result,state="missing")
    minimum=required_mib(model,match.get("size"),memory_stats()[1])
    result["minimum_mib"]=minimum
    if memory is not None and memory<minimum:
        return dict(result,state="memory")
    return dict(result,state="busy" if gate.locked() else "ready")
