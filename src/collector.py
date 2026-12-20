"""One recorder per project, independent of HTTP and browser sessions."""
from collections import deque
from contextlib import contextmanager
import math
import json
import os
from threading import Event, Lock, Thread
import time

from . import asa
from .safety import SafetyManager, assess
from .safety_reader import Reader
from .actuation import KspActuator, inventory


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
    def __init__(self, pilot=None, inspections=None):
        self.inspections = inspections
        self.pilot = pilot
        self.parts = None
        self.lock = Lock()
        self.stop = Event()
        self.running = False
        self.phase = "idle"
        self.status = "Sem coleta configurada"
        self.since = time.monotonic()
        self.selection = {}
        self.latest = None
        self.timestamp = None
        self.sequence = 0
        self.events = deque(maxlen=100)
        self.worker = None
        self.reader = Reader()
        self.safety = SafetyManager()

    def transition(self, phase, detail):
        if self.phase != phase or self.status != detail:
            self.since = time.monotonic()
            self.events.append(f"{asa.now()[11:19]} UTC · {detail}")
        self.phase, self.status = phase, detail

    def check_delay(self, now):
        origin = self.timestamp if self.phase == "recording" else self.since
        if self.phase in ("recording", "waiting") and now-origin > 2:
            self.transition("stale", "Sem atualização · UT sem avanço ou fluxo interrompido")

    def publish(self, msg):
        if isinstance(msg, asa.Link):
            self.reader.bind(msg)
            if self.pilot:
                adapter = KspActuator(msg.conn, msg.vessel)
                stage = (msg.metadata or {}).get("current_stage")
                if not self.pilot.expected_link(adapter, msg.session, stage):
                    self.pilot.disconnect("Atualizando vínculo e inventário")
                info = inventory(msg.vessel)
                self.parts = info["parts"]
                self.pilot.bind(adapter, msg.session, info, stage)
            if self.inspections:
                self.inspections.bind(msg)
            return
        if isinstance(msg, str) or isinstance(msg, asa.Signal) and msg.phase not in ("paused", "waiting"):
            self.reader.bind(None)
        if self.inspections and isinstance(msg, (asa.Signal, str)):
            if isinstance(msg, str) or msg.phase not in ("paused", "waiting"):
                self.inspections.bind(None)
        if self.pilot:
            if isinstance(msg, asa.Signal):
                if msg.phase in ("paused", "waiting"):
                    self.pilot.suspend(msg.detail)
                else:
                    self.pilot.disconnect(msg.detail)
                    self.parts = None
            elif isinstance(msg, dict):
                self.pilot.sample(msg, json.loads(msg.get("control_inputs", "{}")), self.reader.snapshot(msg))
            else:
                self.pilot.disconnect(str(msg))
        with self.lock:
            self.sequence += 1
            if isinstance(msg, asa.Signal):
                self.transition(*msg)
                return
            if isinstance(msg, str):
                self.phase, self.status = "disconnected", msg
                self.events.append(msg)
                return
            now = time.monotonic()
            self.check_delay(now)
            self.transition("recording", "Gravação ativa")
            self.latest = {k: "NaN" if isinstance(v, float) and not math.isfinite(v) else v
                           for k, v in msg.items()}
            if self.safety.observe(self.latest):
                self.events.append("Regressão temporal · possível reversão")
            self.timestamp = now
            if msg.get("events") or msg.get("missing"):
                missing = " | ausentes " + msg["missing"] if msg.get("missing") else ""
                self.events.append(f"UT {msg['ut']:.2f} · {msg.get('events','')}{missing}")

    def snapshot(self):
        with self.lock:
            now = time.monotonic()
            self.check_delay(now)
            age = None if self.timestamp is None else round(now-self.timestamp, 1)
            separated = self.safety.separated
            result = dict(seq=self.sequence, running=self.running, status=self.status,
                        phase=self.phase, age=age, selection=self.selection,
                        row=self.latest, events=list(self.events),
                        recording=self.running and self.phase == "recording")

        row = result["row"] or {}
        result["safety"] = assess(row, self.reader.snapshot(row), separated, result["phase"])
        if self.pilot and result["recording"]:
            plan = self.pilot.plan
            if plan.get("ut") == row.get("ut") and "energy" in plan:
                result["safety"]["energy"] = plan["energy"]
                result["safety"]["approved"] = self.pilot._go()
                result["safety"]["checks"]["Autorização técnica"] = self.pilot.preflight
        return result

    def start(self, mission, revision):
        with self.lock:
            if self.running:
                raise BlockingIOError
            guard = exclusive("collector")
            guard.__enter__()
            self.running = True
            self.latest = None
            self.events.clear()
            self.timestamp = None
            self.selection = dict(mission=mission, revision=revision)
            self.transition("connecting", f"Conectando · {mission} · {revision}")
            self.sequence += 1
            self.stop.clear()

            def run():
                status = asa.Signal("idle", "Coleta encerrada")
                try:
                    asa.monitor(mission, revision=revision, stop=self.stop, emit=self.publish)
                except Exception as exc:
                    status = asa.Signal("error", "Erro de atualização · " + type(exc).__name__)
                finally:
                    self.publish(status)
                    with self.lock:
                        guard.__exit__(None, None, None)
                        self.running = False

            self.worker = Thread(target=run, name="ASA-CSV")
            self.worker.start()

    def finish(self):
        if self.inspections:
            self.inspections.bind(None)
        if self.pilot:
            self.pilot.disconnect("Coleta interrompida")
        with self.lock:
            self.stop.set()
            worker = self.worker
        if worker:
            worker.join()
