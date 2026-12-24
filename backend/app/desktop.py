"""Runs the backend for the desktop app."""

import socket
import sys
import threading

import uvicorn

from app.main import app


def main() -> None:
    # The port is open before it is announced, so the window's first requests wait instead of fail.
    listener = socket.create_server(("127.0.0.1", 0))
    print(listener.getsockname()[1], flush=True)
    # Nothing reads the output after the port, and a full pipe would block the backend.
    server = uvicorn.Server(uvicorn.Config(app, access_log=False, timeout_graceful_shutdown=2))
    threading.Thread(target=_stop_with_the_window, args=(server,), daemon=True).start()
    server.run(sockets=[listener])


def _stop_with_the_window(server: uvicorn.Server) -> None:
    """The desktop app holds our input open. It closes when the app ends, even after a crash."""
    sys.stdin.buffer.read()
    server.should_exit = True


if __name__ == "__main__":
    main()
