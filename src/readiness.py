"""Offline mass ledger and impulsive estimates. Never substitutes for propagation."""
from dataclasses import dataclass
from math import expm1, sqrt

from .physics import G0, circular, delta_v, valid


@dataclass(frozen=True)
class Burn:
    stage: int
    motor: str
    fuel: float
    discard: float
    thrust_vac: float
    isp_vac: float
    isp_sea: float


# Design hypothesis verified against the saved assembly and stock part definitions.
EXPLORER_III = (
    Burn(4, "LV-T30 Reliant", 6000, 1250+6*125+4*10+40, 240000, 310, 265),
    Burn(2, "LV-T45 Swivel", 4000, 0, 215000, 320, 250),
)


def ledger(mass, burns, pressure_fraction=0.):
    """Separate non-overlapping stages at full power and constant pressure."""
    if not valid(mass, pressure_fraction) or not 0 <= pressure_fraction <= 1 or not burns:
        raise ValueError("Massa, pressão ou sequência inválida")
    result = []
    for b in burns:
        if (not valid(b.fuel, b.discard, b.isp_vac, b.isp_sea, b.thrust_vac)
                or min(b.fuel, b.isp_vac, b.isp_sea, b.thrust_vac) <= 0
                or b.discard < 0 or mass <= b.fuel+b.discard
                or result and b.stage >= result[-1]["stage"]):
            raise ValueError("Estágio inconsistente")
        end = mass-b.fuel
        isp = b.isp_vac + pressure_fraction*(b.isp_sea-b.isp_vac)
        flow = b.thrust_vac/(G0*b.isp_vac)
        result.append(dict(motor=b.motor, stage=b.stage, start=mass, fuel=b.fuel, end=end,
                           discard=b.discard, isp=isp, thrust=flow*G0*isp, duration=b.fuel/flow,
                           dv=delta_v(mass, end, isp)))
        mass = end-b.discard
    return result


def explorer_plan(periapsis=30000., buffer=0.):
    """Kerbin, equatorial prograde. Optional additional reserve in m/s."""
    radius, mu, target = 600000., 3.5316e12, 100000.
    if not valid(periapsis, buffer) or not 0 <= periapsis < 70000 or not 0 <= buffer <= 2000:
        raise ValueError("Periastro ou reserva fora do domínio")
    stages = ledger(15470, EXPLORER_III)
    sea = ledger(15470, EXPLORER_III, 1)
    speed = circular(mu, radius+target)
    ra, rp = radius+target, radius+periapsis
    braking = speed-sqrt(mu*(2/ra-2/(ra+rp)))
    reserve = braking+buffer
    upper = stages[-1]
    fuel = upper["end"]*expm1(reserve/(G0*upper["isp"]))
    total = sum(b["dv"] for b in stages)
    return dict(stages=stages, vacuum=total, sea=sum(b["dv"] for b in sea),
                twr=sea[0]["thrust"]/(sea[0]["start"]*mu/radius**2),
                speed=speed, braking=braking, reserve=reserve, fuel=fuel,
                ascent=total-reserve, periapsis=periapsis)
