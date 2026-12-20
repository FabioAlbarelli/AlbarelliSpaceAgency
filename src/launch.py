"""Single local instance, cooperative shutdown and browser readiness."""
import argparse
from contextlib import closing
import http.client
import json
import os
import re
import secrets
import socket
from threading import Event, Thread
import time
import webbrowser

import uvicorn

from . import asa
from .collector import exclusive
from .web import create_app
from .pilot_socket import SOCKET_OPTIONS

HOST = "127.0.0.1"
RUNTIME = asa.ROOT/".asa-runtime"
STATE = RUNTIME/"server.json"
CLI = RUNTIME/"cli"


def request(port, token=None):
    with closing(http.client.HTTPConnection(HOST, port, timeout=1)) as client:
        if token:
            client.request("POST", "/api/shutdown", headers={"X-ASA": "1", "X-Instance": token})
        else:
            client.request("GET", "/api/health")
        response = client.getresponse()
        if response.status != 200:
            return False
        data = json.loads(response.read(1024))
        return data.get("stopping") if token else data.get("service") == "ASA"


def ready(port):
    try:
        return request(port)
    except (OSError, ValueError, http.client.HTTPException):
        return False


def existing():
    if STATE.exists():
        state = json.loads(STATE.read_text())
        if ready(state["port"]):
            return state


def display(port, browse):
    url = f"http://{HOST}:{port}"
    print("ASA - Mission Control", url, flush=True)
    if browse:
        webbrowser.open(url)


def serve(port, browse, fallback=False):
    if not (asa.ROOT/"frontend/dist/index.html").exists():
        raise SystemExit("Interface ausente. Execute Instalar.bat.")
    with exclusive("server"):
        sock = socket.socket()
        with sock:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            try:
                sock.bind((HOST, port))
            except OSError as exc:
                if not fallback:
                    raise SystemExit(f"Porta {port} indisponível. Use --port com outra porta. {exc}")
                sock.bind((HOST, 8001))
                port = 8001
                print("Porta 8000 indisponível. Usando 8001.", flush=True)
            token = secrets.token_hex(32)

            def shutdown():
                server.should_exit = True

            app = create_app(token=token, shutdown=shutdown)
            server = uvicorn.Server(uvicorn.Config(app, host=HOST, port=port, access_log=False,
                                                    proxy_headers=False, **SOCKET_OPTIONS))
            STATE.write_text(json.dumps(dict(port=port, token=token)))

            def wait_ready():
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    if server.should_exit:
                        return
                    if server.started and ready(port):
                        display(port, browse)
                        return
                    time.sleep(.1)
                print("Servidor não confirmou disponibilidade.")
                shutdown()

            Thread(target=wait_ready, daemon=True).start()
            try:
                server.run(sockets=[sock])
            finally:
                STATE.unlink(missing_ok=True)


def stop():
    state = existing()
    if state and not request(state["port"], state["token"]):
        raise SystemExit("Encerramento recusado pela instância.")
    if CLI.exists():
        CLI.unlink(missing_ok=True)
    for _ in range(200):
        try:
            with exclusive("server"), exclusive("collector"):
                print("ASA encerrado.")
                return
        except BlockingIOError:
            time.sleep(.1)
    raise SystemExit("ASA ainda está encerrando. Verifique o terminal.")


def terminal(args):
    if not re.fullmatch("ASA-[0-9]{3,}", args.mission):
        raise SystemExit("Missão inválida")
    if args.probe:
        return asa.monitor(args.mission, True)
    with exclusive("collector"):
        CLI.touch()
        done = Event()
        def watch():
            while not done.wait(.2):
                if not CLI.exists():
                    done.set()
        Thread(target=watch, daemon=True).start()
        try:
            return asa.monitor(args.mission, revision=args.revision, stop=done)
        finally:
            done.set()
            CLI.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stop", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=os.getenv("ASA_PORT"))
    parser.add_argument("--cli", action="store_true")
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--mission", default="ASA-001")
    parser.add_argument("--revision", default="")
    args = parser.parse_args()
    if args.stop:
        return stop()
    if args.cli or args.probe:
        return terminal(args)
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("Porta inválida")
    state = existing()
    if state:
        return display(state["port"], not args.no_browser)
    serve(args.port or 8000, not args.no_browser, args.port is None)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Encerrado.")
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise SystemExit(f"Falha ao iniciar ou encerrar ASA: {exc}")
