"""Small, explicit kRPC surface for manual KSP inputs. No automation."""
from dataclasses import dataclass
from enum import Enum
import math
from typing import Protocol

import krpc

AXES = ("pitch", "yaw", "roll")
SWITCHES = ("sas", "rcs", "gear", "brakes", "lights")
INPUTS = ("throttle", *AXES, *SWITCHES)


class Quantity(str, Enum):
    THRUST = "thrust"
    ACCELERATION = "acceleration"
    SPEED = "speed"
    ATTITUDE = "attitude"
    ALTITUDE = "altitude"
    DIRECTION = "direction"


@dataclass(frozen=True)
class Proposal:
    channel: str
    value: float


class Controller(Protocol):
    """Future calculations receive a sample only, never a simulator handle."""
    quantity: Quantity

    def propose(self, sample: dict, target: float | tuple[float, ...]) -> tuple[Proposal, ...]: ...


class Rejected(ValueError):
    pass


def validate(channel, value):
    if channel in SWITCHES:
        if type(value) is not bool:
            raise Rejected("Estado deve ser ligado ou desligado")
    elif channel in AXES or channel == "throttle":
        low = 0 if channel == "throttle" else -1
        if type(value) not in (float, int) or not low <= value <= 1 or not math.isfinite(value):
            raise Rejected(f"Valor fora de {low} a 1")
    else:
        raise Rejected("Comando não permitido")


class Actuator(Protocol):
    vessel_id: str

    def verify(self) -> bool: ...
    def stage(self) -> int: ...
    def layout(self) -> list: ...
    def read(self, channel: str) -> float | bool: ...
    def apply(self, channel: str, value: float | bool) -> None: ...


class KspActuator:
    def __init__(self, conn, vessel):
        self.conn = conn
        self.vessel = vessel
        self.vessel_id = str(krpc.get_object_id(vessel))
        self.control = vessel.control

    def verify(self):
        if self.conn.krpc.game_scene.name != "flight" or self.conn.krpc.paused:
            return False
        active = self.conn.space_center.active_vessel
        return (active is not None and str(krpc.get_object_id(active)) == self.vessel_id
                and self.control.state.name == "full")

    def layout(self):
        staged = []
        for part in self.vessel.parts.all:
            index = part.stage
            if index >= 0:
                staged.append((index, part.name))
        return sorted(staged)

    def stage(self):
        if self.control.stage_lock:
            raise Rejected("Sequência de estágios bloqueada pelo jogo")
        return self.control.current_stage

    def read(self, channel):
        return getattr(self.control, "current_stage" if channel == "stage" else channel)

    def apply(self, channel, value):
        if channel == "stage":
            # Authority checked the stage lock, number and deadline immediately before dispatch.
            self.control.activate_next_stage()
        else:
            validate(channel, value)
            setattr(self.control, channel, value)


def modulation(names, independent, flag):
    if names and "SolidFuel" in names:
        return "Fixo · SolidFuel"
    if independent:
        return "Potência independente"
    if names and {"LiquidFuel", "Oxidizer"}.issubset(names):
        return "Modulável estimado · combustível líquido"
    if flag is True:
        return "Modulável segundo documentação · verificar"
    return "Modulação indeterminada"


def inventory(vessel):
    """Read once per inventory refresh. Unknown is distinct from absent."""
    parts, engines = None, []
    try:
        parts = [{"name": p.name, "title": p.title} for p in vessel.parts.all]
    except (krpc.error.RemoteError, AttributeError):
        pass
    try:
        for index, engine in enumerate(vessel.parts.engines, 1):
            try:
                names = engine.propellant_names
                independent = engine.independent_throttle
                flag = engine.throttle_locked
                kind = modulation(names, independent, flag)
                engines.append(dict(index=index, name=engine.part.title, kind=kind,
                                    throttle_locked=flag))
            except (krpc.error.RemoteError, AttributeError):
                engines.append(dict(index=index, name=f"Motor {index}", kind="N/D"))
    except (krpc.error.RemoteError, AttributeError):
        return dict(parts=parts, engines=None)
    return dict(parts=parts, engines=engines)
