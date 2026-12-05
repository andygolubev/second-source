"""Manage this checkout's native foreground server via an owner-only Unix socket."""

import fcntl
import os
import socket
import sys
import threading
from pathlib import Path

from waitress import create_server
from second_source.app import create_app
from second_source.graph import ROOT


def main():
    directory = Path(os.environ.get("SECOND_SOURCE_DATA", ROOT / "data")).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    control = str(directory / "control.sock")
    if sys.argv[1] == "stop":
        with socket.socket(socket.AF_UNIX) as client:
            try:
                client.connect(control)
            except (FileNotFoundError, ConnectionRefusedError):
                print("No native reader running.")
                return
            client.sendall(b"stop")
        return
    with (
        (directory / ".owner").open("a") as lock,
        socket.socket(socket.AF_UNIX) as listener,
    ):
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit(
                "This investigation directory already has a server. Run make stop first."
            )
        proxy = {}
        if os.environ.get("SECOND_SOURCE_TLS_PROXY") == "1":
            proxy = dict(trusted_proxy="127.0.0.1", trusted_proxy_headers={"x-forwarded-proto"})
        server = create_server(
            create_app(directory, live=sys.argv[1] == "live"),
            host="127.0.0.1",
            port=int(os.environ.get("PORT", "8765")),
            **proxy,
        )
        Path(control).unlink(missing_ok=True)
        listener.bind(control)
        os.chmod(control, 0o600)
        listener.listen()

        def stop():
            while True:
                client, _ = listener.accept()
                with client:
                    if client.recv(4) == b"stop":
                        import signal

                        os.kill(os.getpid(), signal.SIGINT)
                        return

        threading.Thread(target=stop, daemon=True).start()
        print(f"Second Source · http://127.0.0.1:{server.effective_port}", flush=True)
        try:
            server.run()
        finally:
            server.close()
            Path(control).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
