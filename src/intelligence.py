"""One coalescing background reader per web app, using the collector's binding."""
from collections import Counter
from importlib.metadata import version
import json
import math
import os
from threading import Lock, Thread
import time
from uuid import uuid4

from . import asa
from .planetary import planet, checkpoint, issues, location, diagnostic
from .vehicle import vehicle


def signature(record):
    components = record["vehicle"]["components"]
    parts = [c["part"] for c in components]
    names = {item["id"]["value"]: item["name"]["value"] for item in parts}
    layout = Counter()
    for item in parts:
        content = [item[k]["value"] for k in ("name", "stage", "decouple_stage", "modules")]
        content.append(names.get(item["parent"]["value"]))
        content.extend(item[k]["value"] for k in ("dry_mass", "crossfeed"))
        layout[json.dumps(content, ensure_ascii=False)] += 1
    return layout


def archive(path, record):
    path.mkdir(parents=True, exist_ok=True)
    last = next(history(path, record["context"]["vessel"]), None)
    if last:
        a, b = signature(last), signature(record)
        record["changes"] = dict(previous=last["utc"], added=dict(b-a), removed=dict(a-b))
    name = str(time.time_ns()) + "-" + uuid4().hex
    tmp = path / (name + ".tmp")
    try:
        tmp.write_text(json.dumps(record, ensure_ascii=False, allow_nan=False), encoding="utf8")
        tmp.replace(path / (name + ".json"))
    finally:
        tmp.unlink(missing_ok=True)


def history(path, name=None):
    for file in sorted(path.glob("*.json"), reverse=True):
        if file.is_symlink():
            continue
        try:
            record = json.loads(file.read_text(encoding="utf8"))
            if record["schema"] == 1 and (name is None or record["context"]["vessel"] == name):
                yield record
        except (OSError, ValueError, KeyError, TypeError):
            continue


def scan(link, row, query):
    errors = []
    token = issues.set(errors)
    scope = location.set("veículo")
    try:
        result = _scan(link, row, query)
        result["issues"] = errors
        return result
    finally:
        location.reset(scope)
        issues.reset(token)


def required(obj, key):
    """Identity and clock reads cannot degrade to a partial result."""
    checkpoint.get()()
    try:
        return getattr(obj, key)
    except Exception as exc:
        exc.inspection_call = f"{type(obj).__name__}.{key}"
        raise


def _scan(link, row, query):
    start = time.monotonic()
    sc = link.conn.space_center
    vessel = link.vessel
    body = required(required(vessel, "orbit"), "body")
    control = required(vessel, "control")
    stage = required(control, "current_stage")
    if (stage != row.get("current_stage", stage) or required(sc, "active_vessel") != vessel
            or required(body, "name") != row["body"] or required(vessel, "name") != row["vessel"]):
        raise RuntimeError("Vínculo alterado")
    context = {k: row.get(k) for k in ("mission", "revision", "session", "vessel", "body", "version")}
    context.update(krpc_client=version("krpc"), game=os.getenv("ASA_GAME_VERSION"), mods=os.getenv("ASA_MOD_PROFILE"),
                   ut_start=required(sc, "ut"), **query)
    context["current_stage"] = stage
    data = vehicle(vessel, body)
    location.set("catálogo planetário")
    catalog = {}
    for name, b in required(sc, "bodies").items():
        location.set(f"corpo · {name}")
        catalog[name] = planet(b, query["height"], query["latitude"], query["longitude"],
                               40 if name == row["body"] and query.get("detailed") else 4)
    location.set("vínculo final")
    context["ut_end"] = required(sc, "ut")
    if (required(sc, "active_vessel") != vessel or required(control, "current_stage") != stage or
            required(required(vessel, "orbit"), "body") != body or required(vessel, "name") != row["vessel"]
            or context["ut_end"] < context["ut_start"]):
        raise RuntimeError("Inspeção inconsistente")
    return dict(schema=1, utc=asa.now(), context=context, vehicle=data, catalog=catalog,
                elapsed=round(time.monotonic()-start, 3))


class Inspections:
    def __init__(self, path, reader=scan):
        self.path, self.reader = path, reader
        self.lock = Lock()
        self.link = self.pending = self.row = None
        self.current = self.failure = None
        self.busy = False
        self.status = "Aguardando coleta"

    def bind(self, link):
        with self.lock:
            self.link, self.row, self.pending = link, None, None
            self.current = self.failure = None
            self.status = "Aguardando amostra" if link else "Sem vínculo de inspeção"
            if link and link.metadata:
                self.row = link.metadata
                self._schedule(dict(height=0, latitude=0, longitude=0))

    def snapshot(self):
        # Never fall back to a previous archive while a vessel is bound.
        with self.lock:
            linked = self.link is not None
            result = dict(status=self.status, busy=self.busy, linked=linked,
                          failure=self.failure, latest=self.current, binding=self.row)
        if not linked:
            result["latest"] = next(history(self.path), None)
        return result

    def request(self, height, latitude, longitude, detailed=False):
        with self.lock:
            if not self.link or not self.row or self.busy:
                return False
            self._schedule(dict(height=height, latitude=math.radians(latitude), longitude=math.radians(longitude), detailed=detailed))
            return True

    def _schedule(self, query):
        self.current = self.failure = None
        self.pending = (self.link, self.row, query)
        if not self.busy:
            self.busy = True
            Thread(target=self._work, name="ASA-inspection", daemon=True).start()

    def _work(self):
        while True:
            with self.lock:
                if not self.pending:
                    self.busy = False
                    return
                link, row, query = self.pending
                self.pending = None
                self.status = "Inspecionando"
            def guard():
                if self.link is not link:
                    raise InterruptedError
                time.sleep(.001)
            token = checkpoint.set(guard)
            result = failure = None
            try:
                result = self.reader(link, row, query)
                if self.link is link:
                    archive(self.path, result)
                count = len(result.get("issues", []))
                status = f"Inspeção parcial · {count} falha(s)" if count else "Inspeção registrada"
            except Exception as exc:
                result = None
                failure = diagnostic(exc, getattr(exc, "inspection_call", "scan / vínculo ou arquivo"))
                status = "Inspeção interrompida · " + type(exc).__name__
            finally:
                checkpoint.reset(token)
            with self.lock:
                if self.link is link:
                    self.status = status
                    self.current, self.failure = result, failure
