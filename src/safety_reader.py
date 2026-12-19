"""Passive background reader. Never waits in the CSV writer."""
from math import acos, hypot
from threading import Event, Thread
from time import monotonic

from .planetary import clean, read


def identify(chute):
    part = read(chute, "part")
    name, title = read(part, "name"), read(part, "title")
    label = f"{name} {title}".lower()
    role = ("auxiliar" if "drogue" in label else "principal"
            if name in ("parachuteSingle", "parachuteRadial", "parachuteLarge") or "mk16" in label
            else None)
    return dict(name=title or name, role=role, stage=read(part, "stage"),
                atm=read(chute, "deploy_min_pressure"), agl=read(chute, "deploy_altitude"),
                safe=read(chute, "safe_state"))


def propulsion(engines):
    if engines is None:
        return None
    thrust = [read(e, "max_thrust") for e in engines]
    if any(t is not None and t > 0 for t in thrust):
        return True
    return None if None in thrust else False


def alignment(vessel):
    frame = vessel.orbit.body.reference_frame  # rotating body, not a co-moving origin
    v, f = read(vessel, "velocity", frame), read(vessel, "direction", frame)
    if v and f and hypot(*v) > 1 and hypot(*f):
        dot = -sum(x*y for x, y in zip(v, f))/(hypot(*v)*hypot(*f))
        return acos(max(-1., min(1., dot)))


class Reader:
    def __init__(self):
        self.cancel = Event()
        self.latest = None

    def bind(self, link):
        self.cancel.set()
        self.cancel = Event()
        self.latest = None
        if link:
            Thread(target=self.run, args=(link, self.cancel), daemon=True, name="ASA-Safety").start()

    def snapshot(self, row):
        item = self.latest
        if item:
            token, start, session, stage, data = item
            if (token is self.cancel and monotonic()-start < 2 and session == row.get("session")
                    and stage == row.get("current_stage")):
                return data
        return {}

    def run(self, link, cancel):
        vessel = link.vessel
        try:
            stage = vessel.control.current_stage
            body = vessel.orbit.body
            parts = vessel.parts.all
            equipment = []
            for p in parts:
                if cancel.is_set():
                    return
                modules = [read(m, "name") for m in read(p, "modules") or []]
                for name in ("ModuleAblator", "ModuleLandingLeg", "ModuleWheelDeployment",
                             "ModuleEngines", "ModuleEnginesFX"):
                    if name in modules:
                        equipment.append(dict(name=read(p, "title"), stage=read(p, "stage"), module=name))
            engines = read(vessel.parts, "engines")
            capacity = read(read(vessel, "resources"), "max", "ElectricCharge")
            gravity = read(body, "surface_gravity")
            atmosphere = read(body, "has_atmosphere")
            index = 0
            hot = {}
            while not cancel.is_set():
                start = monotonic()
                chutes = link.chutes  # Same order and objects as state streams.
                data = dict(capacity=capacity, gravity=gravity, atmosphere=atmosphere, equipment=equipment,
                            control=read(vessel.control, "state"), comm=read(read(vessel, "comms"), "can_communicate"),
                            propulsion=propulsion(engines),
                            retro=alignment(vessel), inventory=chutes is not None,
                            chutes={str(i): identify(c) for i, c in enumerate(chutes or [], 1)})
                if parts:
                    part = parts[index % len(parts)]
                    index += 1
                    data["thermal"] = dict(name=read(part, "title"), temperature=read(part, "temperature"),
                                           limit=read(part, "max_temperature"), skin=read(part, "skin_temperature"),
                                           skin_limit=read(part, "max_skin_temperature"))
                    thermal = data["thermal"]
                    key = (index-1) % len(parts)
                    if any(thermal[b] and thermal[a] is not None and thermal[a] >= .9*thermal[b]
                           for a, b in (("temperature", "limit"), ("skin", "skin_limit"))):
                        hot[key] = start, thermal
                    else:
                        hot.pop(key, None)
                    data["hot"] = [dict(item, age=round(start-seen, 1)) for seen, item in hot.values()]
                if cancel.is_set() or vessel.control.current_stage != stage:
                    return
                self.latest = cancel, start, link.session, stage, clean(data)
                cancel.wait(.5)
        except Exception:
            # Disconnected/invalid kRPC objects expire immediately, next binding restarts.
            if not cancel.is_set():
                self.latest = None
