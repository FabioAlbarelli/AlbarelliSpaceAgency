"""ASA Flight Control • monitor passivo para KSP 1."""
import argparse
import csv
from datetime import datetime, timezone
import json
from pathlib import Path
from threading import Lock
import time
from uuid import uuid4

import krpc
from krpc.error import RemoteError

if __package__:
    from .postflight import events
else:
    from postflight import events

VERSION = "0.2.0"
ATTITUDE = ["pitch", "heading", "roll"]
ROOT = Path(__file__).resolve().parents[1]
HZ = 5
FLIGHT = """mean_altitude surface_altitude bedrock_altitude latitude longitude
vertical_speed horizontal_speed speed acceleration pitch heading roll
static_pressure dynamic_pressure""".split()
VESSEL = "met mass thrust available_thrust situation".split()
ORBIT = "apoapsis_altitude periapsis_altitude".split()
FIELDS = ["ut", *VESSEL, *FLIGHT, "angular_velocity", "current_stage", "throttle", *ORBIT]
ERRORS = (RemoteError, TimeoutError, ConnectionError)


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
        self.streams = []
        self.inventory = None

    def update(self, key, value):
        with self.lock:
            self.values[key] = value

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
        if self.inventory:
            data.update(self.inventory.snapshot())
        return data

    def refresh(self, vessel):
        if self.inventory:
            for stream in self.inventory.streams:
                stream.remove()
        self.inventory = Sensors(self.conn)
        resources = vessel.resources
        for name in sorted(resources.names):
            self.inventory.watch("resource_" + name, resources.amount, name)
        for i, engine in enumerate(vessel.parts.engines, 1):
            self.inventory.watch(f"engine_{i}", getattr, engine, "throttle")


def subscribe(conn, vessel, orbit, body):
    sensors = Sensors(conn)
    frame = body.reference_frame
    sensors.properties(conn.space_center, ["ut"])
    sensors.properties(vessel, VESSEL)
    sensors.properties(vessel.flight(frame), [k for k in FLIGHT if k not in ATTITUDE])
    sensors.properties(vessel.flight(vessel.surface_reference_frame), ATTITUDE)
    sensors.properties(orbit, ORBIT)
    sensors.properties(vessel.control, ["current_stage", "throttle"])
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
        columns = [*meta, "utc", *FIELDS, "twr", "resources", "engine_throttle", "events", "missing"]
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
        while stop is None or not stop.is_set():
            if time.monotonic() >= check:
                if (conn.krpc.game_scene.name != "flight"
                        or conn.space_center.active_vessel != vessel
                        or vessel.orbit.body != body):
                    return
                paused = conn.krpc.paused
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
                    return
                current = data.get("current_stage")
                if current is not None:
                    if stage is not None and current != stage:
                        sensors.refresh(vessel)
                        data = {k: v for k, v in data.items()
                                if not k.startswith(("engine_", "resource_"))}
                        data.update(sensors.inventory.snapshot())
                    stage = current
                row = {key: data.get(key) for key in FIELDS}
                for key in ("angular_velocity", "acceleration"):
                    if row[key] is not None:
                        row[key] = json.dumps(row[key])
                if row["situation"] is not None:
                    row["situation"] = row["situation"].name
                for key, prefix in (("resources", "resource_"), ("engine_throttle", "engine_")):
                    row[key] = json.dumps({k[len(prefix):]: v for k, v in data.items()
                                           if k.startswith(prefix)})
                changes = events(previous, row)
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
                            emit(f"Conectado · {scene} · {status[2] or 'sem veículo'}")
                    if probe:
                        return 0
                    if vessel:
                        record(conn, vessel, mission, ROOT / "telemetry", state, revision, emit, stop)
                        state.clear()
                        break  # close releases all streams before rebuilding
                    state.clear()
                    time.sleep(1)
        except ERRORS as exc:
            print(f"\nFalha kRPC — {exc}")
            if emit:
                emit("Desconectado · nova tentativa")
            if probe:
                return 1
            print("Nova tentativa em 3 s.")
            if stop is None:
                time.sleep(3)
            else:
                stop.wait(3)


if __name__ == "__main__":
    import re
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", action="store_true")
    parser.add_argument("--mission", default="ASA-001")
    parser.add_argument("--probe", action="store_true", help="consulta única sem CSV")
    parser.add_argument("--revision", default="")
    args = parser.parse_args()
    if not re.fullmatch(r"ASA-[0-9]{3,}", args.mission):
        parser.error("Use ASA-001 ou outro número de missão com ao menos três dígitos")
    try:
        raise SystemExit(monitor(args.mission, args.probe, args.revision))
    except KeyboardInterrupt:
        print("\nMonitor encerrado.")
    except OSError as error:
        parser.exit(1, f"Erro local — {error}\n")
