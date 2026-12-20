"""ASA Flight Control • telemetria para KSP 1."""
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from threading import Lock
from typing import NamedTuple
import time
from uuid import uuid4

import krpc
from krpc.error import RemoteError

if __package__:
    from .postflight import events
else:
    from postflight import events

if __package__:
    from .actuation import AXES, SWITCHES
else:
    from actuation import AXES, SWITCHES

VERSION = "0.3.4.1"
ATTITUDE = ["pitch", "heading", "roll"]
ROOT = Path(__file__).resolve().parents[1]
HZ = 5
FLIGHT = """mean_altitude surface_altitude bedrock_altitude latitude longitude
vertical_speed horizontal_speed speed acceleration pitch heading roll
static_pressure dynamic_pressure atmosphere_density true_air_speed mach angle_of_attack static_air_temperature""".split()
VESSEL = "met mass thrust available_thrust situation".split()
ORBIT = "apoapsis_altitude periapsis_altitude".split()
FIELDS = ["ut", *VESSEL, *FLIGHT, "angular_velocity", "current_stage", "throttle", *ORBIT]
ERRORS = (RemoteError, TimeoutError, ConnectionError)


class Link(NamedTuple):
    conn: object
    vessel: object
    session: str
    metadata: dict | None = None
    chutes: tuple | None = None


class Signal(NamedTuple):
    phase: str
    detail: str


def chute_events(previous, states):
    """Positive evidence from the parachute API only."""
    result = []
    labels = {"semi_deployed": "abertura parcial", "deployed": "abertura completa"}
    for key, state in states.items():
        if state is None:
            continue
        if state in labels and state != previous.get(key):
            result.append(f"paraquedas {key} · {labels[state]} observada")
        previous[key] = state
    return result


def now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def twr(data, radius, mu):
    mass, h, thrust = (data.get(k) for k in ("mass", "mean_altitude", "thrust"))
    if mass and mu and h is not None and thrust is not None:
        return thrust * (radius + h) ** 2 / (mass * mu)


class Sensors:
    def __init__(self, conn):
        self.conn = conn
        self.lock = Lock()
        self.values = {}
        self.times = {}
        self.streams = []
        self.inventory = None
        self.chutes = None

    def update(self, key, value):
        with self.lock:
            self.values[key] = value
            self.times[key] = time.monotonic()

    def watch(self, key, func, *args):
        if key != "ut":
            self.update(key, None)
        try:
            stream = self.conn.add_stream(func, *args)
            self.streams.append(stream)
            stream.rate = HZ
            stream.add_callback(lambda value: self.update(key, value))
            stream.add_end_callback(lambda error: self.update(key, None))
        except (RemoteError, AttributeError) as exc:
            if key == "ut":
                raise
            print(f"Indisponível {key} — {exc}")

    def properties(self, obj, keys):
        for key in keys:
            self.watch(key, getattr, obj, key)

    def snapshot(self):
        with self.lock:
            data = self.values.copy()
            now_mono = time.monotonic()
            delayed = {k for k, v in data.items() if v is not None and now_mono-self.times[k] > 2}
        if self.inventory:
            inventory = self.inventory.snapshot()
            delayed.update(inventory.pop("_delayed", ()))
            data.update(inventory)
        if delayed:
            data["_delayed"] = delayed
        return data

    def refresh(self, vessel):
        if self.inventory:
            for stream in self.inventory.streams:
                stream.remove()
        self.inventory = Sensors(self.conn)
        resources = vessel.resources
        for name in sorted(resources.names):
            self.inventory.watch("resource_" + name, resources.amount, name)
        try:
            self.chutes = tuple(vessel.parts.parachutes)
            for i, chute in enumerate(self.chutes, 1):
                self.inventory.watch(f"chute_{i}", getattr, chute, "state")
        except (RemoteError, AttributeError):
            self.chutes = None
            self.inventory.update("chute_unknown", None)
        for i, engine in enumerate(vessel.parts.engines, 1):
            self.inventory.watch(f"engine_{i}", getattr, engine, "throttle")


def subscribe(conn, vessel, orbit, body):
    sensors = Sensors(conn)
    frame = body.reference_frame
    sensors.properties(conn.space_center, ["ut"])
    sensors.properties(vessel, VESSEL)
    sensors.properties(vessel.flight(frame), [k for k in FLIGHT if k not in ATTITUDE])
    local = vessel.surface_reference_frame
    sensors.properties(vessel.flight(local), ATTITUDE)
    for key, axis in (("forward_local", (0., 1., 0.)), ("right_local", (1., 0., 0.))):
        sensors.watch(key, conn.space_center.transform_direction, axis, vessel.reference_frame, local)
    sensors.properties(orbit, ORBIT)
    control = vessel.control
    sensors.properties(control, ["current_stage", "throttle"])
    for key in (*AXES, *SWITCHES):
        sensors.watch("input_"+key, getattr, control, key)
    sensors.watch("angular_velocity", vessel.angular_velocity, frame)
    sensors.refresh(vessel)
    return sensors


def display(value):
    return "N/D" if value is None else f"{value:.2f}"


def record(conn, vessel, mission, directory, state=None, revision="", emit=None, stop=None):
    if state is None:
        state = {}
    orbit = vessel.orbit
    body = orbit.body
    radius, mu = body.equatorial_radius, body.gravitational_parameter
    sensors = subscribe(conn, vessel, orbit, body)
    identity = (mission, vessel.name, body.name, revision)
    if state.get("identity") != identity:
        state.clear()
    resume = bool(state)
    session = state.get("session") or uuid4().hex
    meta = dict(session=session, mission=mission, version=VERSION,
                vessel=identity[1], body=identity[2], revision=revision)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{mission}_{session}.csv"
    if not emit:
        print(f"{meta['vessel']} / {meta['body']} — {path}")
    with path.open("a" if resume else "x", encoding="utf-8", newline="") as file:
        columns = [*meta, "utc", *FIELDS, "twr", "resources", "engine_throttle", "forward_local", "right_local", "parachutes", "events", "missing", "stale", "control_inputs"]
        writer = csv.DictWriter(file, columns)
        if not resume:
            writer.writeheader()
            state.update(identity=identity, session=session, previous={})
        file.flush()
        deadline = time.monotonic()
        check = deadline
        previous = state["previous"]
        last_ut = previous.get("ut")
        stage = previous.get("current_stage")
        ready_by = deadline + 1
        last_pause = None
        chutes = {}
        if emit:
            emit(Signal("waiting", f"{identity[1]} · primeira amostra"))
            emit(Link(conn, vessel, session, meta, sensors.chutes))
        while stop is None or not stop.is_set():
            if time.monotonic() >= check:
                if (conn.krpc.game_scene.name != "flight"
                        or conn.space_center.active_vessel != vessel
                        or vessel.orbit.body != body):
                    return
                paused = conn.krpc.paused
                if emit and paused != last_pause:
                    if paused:
                        emit(Signal("paused", "Pausa confirmada pelo KSP"))
                    elif last_pause:
                        emit(Signal("waiting", "Pausa encerrada · aguardando avanço de UT"))
                last_pause = paused
                check = time.monotonic() + 1
            data = sensors.snapshot()
            ut = data.get("ut")
            if "ut" in data and ut is None:
                raise RemoteError("Stream de UT encerrado")
            if (ut is not None and not paused and time.monotonic() < ready_by
                    and any(data.get(k) is None for k in [*FIELDS, *data])):
                time.sleep(.02)
                continue
            if not paused and ut is not None and ut != last_ut:
                if (last_ut is not None and ut < last_ut) or (
                        data.get("met") is not None and data["met"] < previous.get("met", 0)):
                    if emit:
                        emit(Signal("regression", "Regressão UT/MET · possível reversão · nova sessão"))
                    return
                current = data.get("current_stage")
                if current is not None:
                    if stage is not None and current != stage:
                        sensors.refresh(vessel)
                        if emit:
                            emit(Link(conn, vessel, session, dict(meta, current_stage=current), sensors.chutes))
                        if "_delayed" in data:
                            data["_delayed"] = {k for k in data["_delayed"]
                                                if not k.startswith(("engine_", "resource_", "chute_"))}
                        data = {k: v for k, v in data.items()
                                if not k.startswith(("engine_", "resource_", "chute_"))}
                        data.update(sensors.inventory.snapshot())
                    stage = current
                delayed = data.pop("_delayed", set())
                if delayed.intersection(("thrust", "mass", "mean_altitude")):
                    delayed.add("twr")
                row = {key: data.get(key) for key in FIELDS}
                row["control_inputs"] = json.dumps({k: data.get("input_"+k) for k in (*AXES, *SWITCHES)})
                row["stale"] = "|".join(sorted(delayed))
                for key in ("angular_velocity", "acceleration"):
                    if row[key] is not None:
                        row[key] = json.dumps(row[key])
                if row["situation"] is not None:
                    row["situation"] = row["situation"].name
                for key, prefix in (("resources", "resource_"), ("engine_throttle", "engine_")):
                    row[key] = json.dumps({k[len(prefix):]: v for k, v in data.items()
                                           if k.startswith(prefix)})
                for key in ("forward_local", "right_local"):
                    row[key] = json.dumps(data[key]) if data.get(key) is not None else None
                states = {k[6:]: getattr(v, "name", None) for k, v in data.items()
                          if k.startswith("chute_")}
                row["parachutes"] = json.dumps(states)
                changes = events(previous, row) + chute_events(chutes, states)
                # Callback age remains in stale. Constant fields are not transport errors.
                if resume:
                    changes.insert(0, "reconexão")
                    resume = False
                row["events"] = " | ".join(changes)
                row["missing"] = "|".join(sorted(k for k in set(FIELDS).union(data)
                                                  if data.get(k) is None))
                if changes and not emit:
                    print("\n" + row["events"].replace("→", "->"))
                sample = dict(meta, utc=now(), twr=twr(data, radius, mu), **row)
                writer.writerow(sample)
                file.flush()
                if emit:
                    emit(sample)
                last_ut = ut
                if not emit:
                    print(f"MET {display(row['met'])} s | {row['situation']} | altitude "
                      f"{display(row['mean_altitude'])} m | velocidade {display(row['speed'])} m/s "
                      f"| estágio {stage}      ", end="\r", flush=True)
            deadline += 1 / HZ
            delay = deadline - time.monotonic()
            if delay < 0:
                deadline = time.monotonic()
            else:
                time.sleep(delay)


def monitor(mission, probe=False, revision="", emit=None, stop=None):
    state = {}
    while stop is None or not stop.is_set():
        try:
            with krpc.connect(name="ASA Flight Control", address="127.0.0.1",
                              port=50000, timeout=3, stall_timeout=8) as conn:
                previous = None
                while stop is None or not stop.is_set():
                    scene = conn.krpc.game_scene.name
                    vessel = conn.space_center.active_vessel if scene == "flight" else None
                    status = (scene, conn.krpc.paused, vessel.name if vessel else None)
                    if status != previous:
                        print(f"\nCena {scene} | pausa {status[1]} | veículo {status[2] or '—'}")
                        previous = status
                        if emit:
                            emit(Signal("configured" if vessel else "no_vehicle",
                                        f"{scene} · {status[2] or 'sem veículo ativo'}"))
                    if probe:
                        return 0
                    if vessel:
                        try:
                            record(conn, vessel, mission, ROOT / "telemetry", state, revision, emit, stop)
                        finally:
                            if emit:
                                emit(Signal("detached", "Fim do vínculo de voo"))
                        state.clear()
                        break  # close releases all streams before rebuilding
                    state.clear()
                    time.sleep(1)
        except ERRORS as exc:
            print(f"\nFalha kRPC — {exc}")
            if emit:
                phase = "disconnected" if isinstance(exc, (TimeoutError, ConnectionError, krpc.error.ConnectionError)) else "error"
                reason = "Sem conexão kRPC" if phase == "disconnected" else "Erro de atualização"
                emit(Signal(phase, f"{reason} · {type(exc).__name__} · nova tentativa em 3 s"))
            if probe:
                return 1
            print("Nova tentativa em 3 s.")
            if stop is None:
                time.sleep(3)
            else:
                stop.wait(3)
