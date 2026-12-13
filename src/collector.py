"""One recorder per project, independent of HTTP and browser sessions."""
from collections import deque
from contextlib import contextmanager
import math
import os
from threading import Event, Lock, Thread
import time

from . import asa


@contextmanager
def exclusive(name):
    folder = asa.ROOT / ".asa-runtime"
    folder.mkdir(exist_ok=True)
    with (folder/name).open("a+b") as f:
        f.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise BlockingIOError("Instância ASA já ativa") from exc
        yield


class Collector:
    def __init__(self):
        self.lock = Lock()
        self.stop = Event()
        self.running = False
        self.status = "Em espera"
        self.latest = None
        self.timestamp = 0
        self.sequence = 0
        self.events = deque(maxlen=100)
        self.worker = None

    def publish(self, msg):
        with self.lock:
            self.sequence += 1
            if isinstance(msg, str):
                self.status = msg
                self.timestamp = 0
                self.events.append(msg)
                return
            self.status = "Conectado"
            self.latest = {k: "NaN" if isinstance(v, float) and not math.isfinite(v) else v
                           for k, v in msg.items()}
            self.timestamp = time.monotonic()
            if msg.get("events") or msg.get("missing"):
                self.events.append(f"UT {msg['ut']:.2f} · {msg['events']} {msg['missing']}")

    def snapshot(self):
        with self.lock:
            fresh = bool(self.timestamp and time.monotonic()-self.timestamp <= 2)
            return dict(seq=self.sequence, running=self.running, status=self.status,
                        row=self.latest, events=list(self.events), recording=fresh and self.running)

    def start(self, mission, revision):
        with self.lock:
            if self.running:
                raise BlockingIOError
            guard = exclusive("collector")
            guard.__enter__()
            self.running = True
            self.latest = None
            self.events.clear()
            self.timestamp = 0
            self.status = f"Conectando · {mission} · {revision}"
            self.sequence += 1
            self.stop.clear()

            def run():
                status = "Coleta encerrada"
                try:
                    asa.monitor(mission, revision=revision, stop=self.stop, emit=self.publish)
                except Exception as exc:
                    status = "Falha na coleta · " + type(exc).__name__
                finally:
                    self.publish(status)
                    with self.lock:
                        guard.__exit__(None, None, None)
                        self.running = False

            self.worker = Thread(target=run, name="ASA-CSV")
            self.worker.start()

    def finish(self):
        with self.lock:
            self.stop.set()
            worker = self.worker
        if worker:
            worker.join()
