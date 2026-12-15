"""Run the dashboard and read-only collector together in one terminal."""
import subprocess
import sys
import uvicorn
from .serve import reserve, app
from .access import password


def main():
    password()
    with reserve() as listener:
        print("TraceX | http://127.0.0.1:8001/ | Security events",flush=True)
        reader=subprocess.Popen([sys.executable,"-m","backend.wazuh_live",*sys.argv[1:]])
        try:
            uvicorn.Server(uvicorn.Config(app,access_log=False,proxy_headers=False)).run(sockets=[listener])
        finally:
            try:
                reader.wait(timeout=3)
            except subprocess.TimeoutExpired:
                reader.terminate()
                reader.wait(timeout=5)

if __name__=="__main__":
    main()
