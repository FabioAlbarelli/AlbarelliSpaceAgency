"""Explorer III ascent proposals. No connection, authorization or actuator."""
from collections import deque
import json
from math import acos, atan2, cos, degrees, hypot, radians, sin, sumprod

from .physics import local, valid, delta_v
from .postflight import number
from .recovery import mapping

LIMITS = dict(target=(100000, 75000, 200000), heading=(90, 0, 360), roll=(90, -180, 180),
              reserve=(200, 50, 1000), qmax=(30000, 5000, 80000), turn=(60, 25, 180), kick=(7, 2, 15),
              kp=(1.4, .1, 4), ki=(.06, 0, .4), kd=(.85, .1, 3),
              caution=(50, 30, 90), science=(25, 15, 45), critical=(10, 5, 20))
DEFAULTS = {k: v[0] for k, v in LIMITS.items()}
AXES = ("pitch", "yaw", "roll")


def settings(values):
    if not isinstance(values, dict) or not values.keys() <= LIMITS.keys():
        raise ValueError("Parâmetro desconhecido")
    c = DEFAULTS | values
    for k, v in c.items():
        if not valid(v) or not LIMITS[k][1] <= v <= LIMITS[k][2]:
            raise ValueError(k)
    if not c["critical"] < c["science"] < c["caution"]:
        raise ValueError("Energia")
    return c


def clip(x, lo=-1., hi=1.):
    return max(lo, min(hi, x))


def vector(row, key):
    v = row.get(key)
    if isinstance(v, str):
        v = json.loads(v)
    if not isinstance(v, (tuple, list)) or len(v) != 3 or not valid(*v):
        raise ValueError(key)
    return v


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


def basis(pitch, heading, roll):
    p, h, b = map(radians, (pitch, heading, roll))
    f = (sin(p), cos(p)*cos(h), cos(p)*sin(h))
    level = (0., -sin(h), cos(h))
    return f, tuple(x*cos(b)-y*sin(b) for x, y in zip(level, cross(f, level)))


class Attitude:
    def __init__(self):
        self.integral = [0.]*3

    def step(self, row, target, c, dt, gain):
        f, r = vector(row, "forward_local"), vector(row, "right_local")
        if max(abs(hypot(*v)-1) for v in (f, r)) > .03 or abs(sumprod(f, r)) > .04:
            raise ValueError("Base inconsistente")
        up = cross(f, r)
        w = local(vector(row, "angular_velocity"), radians(float(row["latitude"])),
                  radians(float(row["longitude"])))
        tf, tr = basis(target, c["heading"], c["roll"])
        alignment = clip(sumprod(f, tf))
        errors = [atan2(sumprod(tf, axis), alignment) for axis in (up, r)]
        errors.append(atan2(-sumprod(tr, up), sumprod(tr, r)))
        rates = (-sumprod(w, r), sumprod(w, up), -sumprod(w, f))
        commands = {}
        for i, (key, e, rate) in enumerate(zip(AXES, errors, rates)):
            integral = clip(self.integral[i]+dt*e, -.6, .6)
            u = gain*(c["kp"]*e + c["ki"]*integral - c["kd"]*rate)
            if abs(u) < 1 or u*e < 0:
                self.integral[i] = integral
            commands[key] = clip(u)
        return commands, list(map(degrees, errors)), degrees(acos(alignment)), hypot(*w)


def budget(mass, resources, stage):
    lf, ox = (number(resources, k) for k in ("LiquidFuel", "Oxidizer"))
    if stage not in (2, 3, 4, 5) or not valid(lf, ox) or min(lf, ox) < 0:
        return None
    fuel = min(lf/.45, ox/.55)*5
    lower = 0.
    if stage >= 4:
        stock = max(0., fuel-4000)
        lower = delta_v(mass, mass-stock, 310)
        mass -= stock+2080
        fuel -= stock
    upper = delta_v(mass, mass-fuel, 320)
    return lower+upper if valid(lower, upper) else None


class Guidance:
    def __init__(self, config=None):
        self.config = settings(config or {})
        self.pid = Attitude()
        self.pitch = 90.
        self.last = self.ap = self.stage = None
        self.cut = False
        self.energy = deque(maxlen=60)

    def electric(self, ut, charge, capacity):
        if not valid(ut, charge, capacity) or capacity <= 0 or not 0 <= charge <= capacity*1.001:
            self.energy.clear()
            return dict(level="UNKNOWN", percent=None, seconds=None)
        self.energy.append((ut, charge))
        while ut-self.energy[0][0] > 8:
            self.energy.popleft()
        t, initial = self.energy[0]
        pct = charge*100/capacity
        c = self.config
        level = ("CRITICAL" if pct < c["critical"] else "SCIENCE" if pct < c["science"]
                 else "CAUTION" if pct <= c["caution"] else "NORMAL")
        rate = (initial-charge)/(ut-t) if ut-t >= 1 else None
        return dict(level=level, percent=pct, net=rate,
                    seconds=charge/rate if rate and rate > .001 else None)

    def step(self, row, capacity=None):
        c = self.config
        ut = number(row, "ut")
        stage = number(row, "current_stage")
        resources = mapping(row.get("resources"))
        dt = ut-self.last if valid(ut, self.last) else 0
        gap = not 0 < dt <= .65
        if gap or stage != self.stage:
            self.pid = Attitude()
            self.ap = None
        if gap:
            self.energy.clear()
        self.last, self.stage = ut, stage
        explorer = (row.get("vessel"), row.get("revision"), row.get("body")) == (
            "ASA Explorer III", "Rev. 01", "Kerbin")
        electric = self.electric(ut, number(resources, "ElectricCharge"),
                                 capacity if capacity is not None else 50 if explorer else None)
        out = dict(energy=electric, phase="UNKNOWN", reason="Dados insuficientes",
                   next="Controle manual", block="Telemetria inválida", ut=ut, config=c)
        if not explorer:
            return out | dict(reason="Perfil fora do Explorer III Rev. 01")
        h, v, horizontal, speed, q, mass, thrust, available, ap, throttle, lat, lon = (
            number(row, k) for k in "mean_altitude vertical_speed horizontal_speed speed dynamic_pressure mass thrust available_thrust apoapsis_altitude throttle latitude longitude".split())
        if not valid(ut, stage, h, v, horizontal, speed, q, mass, thrust, available, ap, throttle, lat, lon) or (
                mass <= 0 or h < -1000 or min(q, available, thrust, horizontal, speed) < 0):
            return out
        twr = available*(600000+h)**2/(mass*3.5316e12)
        dv = budget(mass, resources, stage)
        slope = max(0., (ap-self.ap)/dt) if self.ap is not None else 0.
        self.ap = ap
        projected = ap + .6*slope
        remaining = c["target"]-projected
        pre = row.get("situation") == "pre_launch"
        if pre:
            self.pitch, self.cut = 90., False
        angle = degrees(atan2(v, horizontal))
        tilt = clip((speed-c["turn"])/85, 0, 1)
        desired = 90. - tilt*clip(90.+c["kick"]-angle, 0., 87.)
        if stage == 2:
            desired = clip(angle-5.-25*clip(ap/c["target"], 0, 1)**2, 0, 65)
        if not pre and not gap and stage in (2, 4):
            limit = dt*(1.4 if q > .7*c["qmax"] else 2.5)
            self.pitch += clip(desired-self.pitch, -limit, limit)
        gain = clip((mass/(7400 if stage == 2 else 15470))**.5, .5, 1.2)
        if stage == 2:
            gain *= .65
        try:
            axes, errors, error, rate = self.pid.step(row, self.pitch, c, 0 if gap else dt, gain)
        except (ValueError, TypeError, KeyError):
            return out
        power = min(1., 2.5/max(.1, twr), c["qmax"]/max(1., q),
                    clip(1-error/40, .25, 1))
        phase, reason, action = "VERTICAL", "Velocidade abaixo da rampa", "Manter vertical"
        if pre:
            phase, reason, action = "PRELAUNCH", "Sem ignição automática", "Revisão do pré-voo"
        elif stage < 2 or self.cut and thrust <= 1:
            phase, reason, action = "HANDOFF", "Propulsão encerrada", "Avaliação orbital manual"
        elif stage == 3 or stage == 4 and thrust <= 1:
            phase, reason, action = "TRANSITION", "Sem empuxo no conjunto inferior", "Confirmação manual de estágio e atitude"
        elif remaining <= 250 or (dv is not None and dv <= c["reserve"]+20) or self.cut:
            self.cut = True
            reason = "Reserva limite" if dv is not None and dv <= c["reserve"]+20 else "Meta de apoastro projetada"
            phase, action = "CUTOFF", "Corte e devolução manual"
        elif remaining < 18000:
            phase, reason, action = "APPROACH", "Apoastro projetado próximo da meta", "Redução progressiva"
            power *= clip(remaining/18000, .08, 1)
        elif stage == 2:
            phase, reason, action = "SECOND", "Swivel com gimbal", "Ganhar velocidade horizontal"
        elif tilt >= 1:
            phase, reason, action = "TURN", "Inclinação acompanha a velocidade", "Curva gravitacional"
        elif tilt > 0:
            phase, reason, action = "KICK", "Rampa por velocidade", "Iniciar inclinação"
        if q > c["qmax"]:
            reason += " · limitar pressão dinâmica"
        if error > 5:
            reason += " · reduzir por desalinhamento"
        block = ""
        stale = set(str(row.get("stale", "")).split("|"))
        out["continuous"] = not gap and stale.isdisjoint(("forward_local","right_local","angular_velocity",
            "apoapsis_altitude","mean_altitude","vertical_speed","speed","dynamic_pressure","horizontal_speed"))
        if not out["continuous"]:
            block = "Fluxo descontínuo ou sensores antigos"
        elif electric["level"] in ("CRITICAL","UNKNOWN"):
            block = "Energia crítica ou desconhecida"
        elif phase in ("PRELAUNCH","HANDOFF","TRANSITION") or stage not in (2,4) or thrust <= 1:
            block = "Fase manual ou sem empuxo confirmado"
        elif (dv is None or twr <= 0 or v < 0 or q > 1.7*c["qmax"] or error > 30
              or abs(errors[2]) > 45 or rate > .7):
            block = "Fora do envelope de controle"
        elif mapping(row.get("control_inputs")).get("sas") is not False:
            block = "SAS ativo ou desconhecido"
        return out | dict(phase=phase, reason=reason, next=action, block=block, axes=axes,
                          errors=errors, error=error, rate=rate, twr=twr, dv=dv, projected=projected,
                          pitch=self.pitch, power=0. if self.cut else None if phase in (
                              "PRELAUNCH","TRANSITION","HANDOFF") else power)
