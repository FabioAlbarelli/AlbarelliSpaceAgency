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

VERSION = "0.1.0"
ROOT = Path(__file__).resolve().parents[1]
HZ = 5
FLIGHT = """mean_altitude surface_altitude bedrock_altitude latitude longitude
vertical_speed horizontal_speed speed acceleration pitch heading roll
static_pressure dynamic_pressure""".split()
VESSEL = "met mass thrust available_thrust situation".split()
ORBIT = "apoapsis_altitude periapsis_altitude".split()
FIELDS = ["ut", *VESSEL, *FLIGHT, "angular_velocity", "current_stage", *ORBIT]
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

    def update(self, key, value):
        with self.lock:
            self.values[key] = value

    def watch(self, key, func, *args):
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
            return self.values.copy()


def subscribe(conn, vessel, orbit, body):
    sensors = Sensors(conn)
    frame = body.reference_frame
    sensors.properties(conn.space_center, ["ut"])
    sensors.properties(vessel, VESSEL)
    sensors.properties(vessel.flight(frame), FLIGHT)
    sensors.properties(orbit, ORBIT)
    sensors.properties(vessel.control, ["current_stage"])
    sensors.watch("angular_velocity", vessel.angular_velocity, frame)
    resources = vessel.resources
    for name in sorted(resources.names):
        sensors.watch("resource_" + name, resources.amount, name)
    for i, engine in enumerate(vessel.parts.engines, 1):
        sensors.watch(f"engine_{i}", getattr, engine, "throttle")
    return sensors


def record(conn, vessel, mission, directory):
    orbit = vessel.orbit
    body = orbit.body
    radius, mu = body.equatorial_radius, body.gravitational_parameter
    sensors = subscribe(conn, vessel, orbit, body)
    session = uuid4().hex
    meta = dict(session=session, mission=mission, version=VERSION,
                vessel=vessel.name, body=body.name)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{mission}_{session}.csv"
    print(f"{meta['vessel']} / {meta['body']} — {path}")
    with path.open("x", encoding="utf-8", newline="") as file:
        columns = [*meta, "utc", *FIELDS, "twr", "resources", "engine_throttle"]
        writer = csv.DictWriter(file, columns)
        writer.writeheader()
        file.flush()
        deadline = time.monotonic()
        check = deadline
        last_ut = stage = None
        while True:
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
            if not paused and ut is not None and ut != last_ut:
                if last_ut is not None and ut < last_ut:
                    return
                current = data.get("current_stage")
                if current is not None:
                    if stage is not None and current != stage:
                        return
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
                writer.writerow(dict(meta, utc=now(), twr=twr(data, radius, mu), **row))
                file.flush()
                last_ut = ut
                print(f"MET {row['met']} s | {row['situation']} | altitude "
                      f"{row['mean_altitude']} m | velocidade {row['speed']} m/s "
                      f"| estágio {stage}      ", end="\r", flush=True)
            deadline += 1 / HZ
            delay = deadline - time.monotonic()
            if delay < 0:
                deadline = time.monotonic()
            else:
                time.sleep(delay)


def monitor(mission, probe=False):
    while True:
        try:
            with krpc.connect(name="ASA Flight Control", address="127.0.0.1",
                              port=50000, timeout=3, stall_timeout=8) as conn:
                previous = None
                while True:
                    scene = conn.krpc.game_scene.name
                    vessel = conn.space_center.active_vessel if scene == "flight" else None
                    status = (scene, conn.krpc.paused, vessel.name if vessel else None)
                    if status != previous:
                        print(f"\nCena {scene} | pausa {status[1]} | veículo {status[2] or '—'}")
                        previous = status
                    if probe:
                        return 0
                    if vessel:
                        record(conn, vessel, mission, ROOT / "telemetry")
                        break  # close releases all streams before rebuilding
                    time.sleep(1)
        except ERRORS as exc:
            print(f"\nFalha kRPC — {exc}")
            if probe:
                return 1
            print("Nova tentativa em 3 s.")
            time.sleep(3)


if __name__ == "__main__":
    import re
    parser = argparse.ArgumentParser()
    parser.add_argument("--mission", default="ASA-001")
    parser.add_argument("--probe", action="store_true", help="consulta única sem CSV")
    args = parser.parse_args()
    if not re.fullmatch(r"ASA-[0-9]{3,}", args.mission):
        parser.error("Use ASA-001 ou outro número de missão com ao menos três dígitos")
    try:
        raise SystemExit(monitor(args.mission, args.probe))
    except KeyboardInterrupt:
        print("\nMonitor encerrado.")
    except OSError as error:
        parser.exit(1, f"Erro local — {error}\n")
