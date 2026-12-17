"""Read-only recovery assessment. SI except stock chute settings (atm)."""
import json
from math import exp, sqrt
from .postflight import number
from .atmosphere import interpolate


def mapping(value):
    try:
        value = json.loads(value) if isinstance(value, str) else value
    except ValueError:
        return {}
    return value if isinstance(value, dict) else {}


def recovery(row, info, separated=False):
    pressure = number(row, "static_pressure")
    height = number(row, "surface_altitude")
    devices = []
    states = mapping(row.get("parachutes"))
    settings = info.get("chutes", {})
    for key in sorted(states.keys() | settings.keys()):
        item = settings.get(key, {})
        minimum = number(item, "atm")
        altitude = number(item, "agl")
        devices.append(dict(item, id=key, state=states.get(key),
                            pressure_ok=None if None in (pressure, minimum) else pressure >= minimum*101325,
                            below_full=None if None in (height, altitude) else height <= altitude))
    observed = [d["state"] for d in devices]
    situation = row.get("situation")
    if situation in ("landed", "splashed"):
        state = situation.upper()
    elif situation == "flying" and (number(row, "mass") == 0 or observed and all(s == "cut" for s in observed)):
        state = "FAILED"
    elif not observed or any(s not in ("armed", "stowed", "cut", "semi_deployed", "deployed") for s in observed):
        state = "UNKNOWN"
    elif all(s == "deployed" for s in observed):
        state = "FULLY_DEPLOYED"
    elif any(s in ("semi_deployed", "deployed") for s in observed):
        state = "SEMI_DEPLOYED"
    elif "armed" in observed:
        state = "ARMED"
    elif separated:
        state = "SEPARATED"
    elif all(d.get("safe") == "safe" for d in devices):
        state = "RECOVERY_READY"
    elif any(d.get("safe") in ("risky", "unsafe") for d in devices):
        state = "RECOVERY_NOT_READY"
    else:
        state = "UNKNOWN"
    return state, devices


def predict(row, state, info, *, delay=4., deceleration=25., step=.25):
    """Vertical, fixed terrain, current configuration held. No assumed future staging."""
    h, vz, mass, rho = (number(row, k) for k in
                        ("surface_altitude", "vertical_speed", "mass", "atmosphere_density"))
    if (row.get("situation") != "flying" or None in (h, vz) or vz >= 0 or h < 0
            or step <= 0 or deceleration <= 0 or delay < 0):
        return {}
    v = -vz
    result = {}
    if state != "FULLY_DEPLOYED":
        distance = delay*v + v*v/(2*deceleration)
        result.update(distance=distance, margin=h-distance)
    if state == "FAILED":
        return {}
    kerbin = row.get("body") == "Kerbin"
    g = number(info, "gravity")
    if g is None and kerbin:
        g = 9.81
    if not g or g <= 0:
        return result
    result["ballistic"] = 2*h/(sqrt(v*v+2*g*h)+v)
    area = number(info, "cda")
    scale = number(info, "scale")
    if kerbin and scale is None:
        scale = 6000.
    if (area is None and kerbin and row.get("vessel") == "ASA Explorer IIb"
            and row.get("revision") == "Rev. 01" and mass == 1050):
        area = {"SEMI_DEPLOYED": 1.1, "FULLY_DEPLOYED": 600.}.get(state, .45)
    profile = info.get("profile")
    asl = number(row, "mean_altitude")
    measured = (profile and asl is not None and profile[0][0] <= asl-h <= asl <= profile[-1][0])
    if (not mass or mass <= 0 or area is None or area < 0 or
            (not measured and (rho is None or rho < 0 or not scale or scale <= 0))):
        return result
    # Positive root of implicit quadratic drag step remains stable for large canopies.
    y, elapsed = h, 0.
    for _ in range(6000):
        density = (interpolate(profile, asl-h+y, "log")[0] if measured
                   else rho*exp(min(15., (h-y)/scale)))
        k = .5*density*area/mass
        free = v + g*step
        end = 2*free/(1+sqrt(1+4*step*k*free))
        drop = (v+end)*step/2
        if y <= drop:
            fraction = y/drop
            result.update(impact=elapsed+step*fraction, landing=v+(end-v)*fraction, cda=area)
            break
        y -= drop
        elapsed += step
        v = end
    return result
