import socket
import uvicorn
from .main import app

ADDRESS = ("127.0.0.1", 8001)


def reserve():
    listener = socket.socket()
    try:
        listener.bind(ADDRESS)
    except OSError as exc:
        listener.close()
        raise SystemExit(
            f"TraceX could not use port 8001 ({exc}). "
            "If TraceX is already running, open http://127.0.0.1:8001/ "
            "or stop the previous TraceX terminal with Ctrl+C before restarting."
        ) from None
    return listener


if __name__ == "__main__":
    with reserve() as listener:
        print("TraceX dashboard  http://127.0.0.1:8001/", flush=True)
        uvicorn.Server(uvicorn.Config(app,access_log=False,proxy_headers=False)).run(sockets=[listener])
