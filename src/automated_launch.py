"""Single authorized ascent profile for ASA-011. Decisions only, no RPC handles."""
from dataclasses import dataclass

from .actuation import Rejected
from .physics import valid
from .postflight import number
from .recovery import mapping

PROFILE = ("ASA-011", "ASA Explorer III", "Rev. 01", "Kerbin")
ORDER = ["parachuteSingle", "Decoupler.1", "liquidEngine2.v2", "Decoupler.1", "liquidEngine.v2"]


def preflight(row, plan, technical, info):
    if not technical or tuple(row.get(k) for k in ("mission", "vessel", "revision", "body")) != PROFILE:
        return "Pré-voo técnico ou identificação pendente"
    if row.get("current_stage") != 5 or row.get("situation") != "pre_launch":
        return "Fora da plataforma"
    if not plan.get("continuous"):
        return "Aguardando telemetria contínua"
    if plan["config"]["target"] != 100000 or plan["config"]["heading"] != 90:
        return "Perfil exige 100 km e rumo 90°"
    names = [part.get("name") for part in info.get("parts") or []]
    if (len(names) != 25 or len(info.get("engines") or []) != 2
            or any(names.count(name) != ORDER.count(name) for name in ORDER)):
        return "Inventário incompatível"
    if row.get("throttle") != 0 or row.get("thrust") != 0 or mapping(row.get("control_inputs")).get("sas") is not False:
        return "Exige potência e empuxo zero e SAS desligado"
    fuel = mapping(row.get("resources"))
    if any((number(fuel, k) or 0) < v for k,v in (("LiquidFuel",899), ("Oxidizer",1099), ("ElectricCharge",45))):
        return "Carga ou propelente insuficiente"
    if plan.get("error", 180) > 5 or plan.get("rate", 1) > .1:
        return "Atitude inicial fora do limite"
    return ""


@dataclass
class Launch:
    stage: int = 5
    pending: int | None = None
    phase: str = "Ignição inferior"
    deadline: float = 0
    burning: bool = False
    cutoff: bool = False
    depleted: bool = False
    needs_power: bool = False

    def observe(self, stage):
        if stage == self.stage:
            return
        if stage is None or stage != self.pending:
            raise Rejected("Mudança de estágio não autorizada")
        self.stage, self.pending = stage, None
        self.burning = self.depleted = False
        self.needs_power = stage in (4, 2)
        self.phase = "Separação" if stage == 3 else "Potência inicial"

    def step(self, row, plan, context, now):
        """At most one transition per UT. Unconfirmed stage actions are never repeated."""
        if self.deadline and now >= self.deadline:
            raise Rejected("Sem confirmação · " + self.phase)
        if self.pending is not None:
            return "wait"
        if self.cutoff:
            return "done" if row.get("throttle") == 0 and row.get("thrust") == 0 else "wait"
        if not context and self.deadline:
            return "wait"  # passive reader rebinding, no actuation
        if (context.get("control") != "full" or context.get("comm") is not True or context.get("hot")
                or context.get("propulsion") is not True or plan.get("energy", {}).get("level") not in
                ("NORMAL", "CAUTION", "SCIENCE") or not plan.get("axes") or not plan.get("continuous")
                or mapping(row.get("control_inputs")).get("sas") is not False):
            raise Rejected("Dados ou vínculo de lançamento insuficientes")
        thrust, ap, v, q, mass = (number(row,k) for k in ("thrust","apoapsis_altitude","vertical_speed","dynamic_pressure","mass"))
        if (not valid(thrust, ap, v, q, mass) or plan["error"] > 30 or abs(plan["errors"][2]) > 45
                or plan["rate"] > .7 or q > 1.7*plan["config"]["qmax"] or v < -1):
            raise Rejected("Fora do envelope de lançamento")
        if self.stage == 5:
            return "stage"
        if ap >= 100000 or plan["phase"] == "CUTOFF":
            return "cut"
        if self.stage == 3:
            if thrust != 0 or row.get("throttle") != 0 or v <= 0:
                raise Rejected("Separação incompatível")
            return "stage" if 7000 <= mass <= 7600 else "wait"
        if self.needs_power:
            if thrust > 1 or row.get("throttle") != 0:
                raise Rejected("Ignição com potência inesperada")
            self.needs_power = False
            return "power"
        if not self.burning:
            if thrust <= 1 or row.get("situation") == "pre_launch":
                return "wait"
            self.burning = True
            self.deadline = 0
            self.phase = "Ascensão"
        if self.stage == 4 and thrust <= 1:
            resources = mapping(row.get("resources"))
            lf, ox = number(resources,"LiquidFuel"), number(resources,"Oxidizer")
            if (not valid(lf,ox) or abs(lf-360) > .5 or abs(ox-440) > .5 or v <= 0
                    or not 9200 <= mass <= 9700 or row.get("situation") not in ("flying","sub_orbital")):
                raise Rejected("Perda de empuxo sem esgotamento confirmado")
            if not self.depleted:
                self.depleted = True
                return "idle"
            return "stage" if row.get("throttle") == 0 else "wait"
        if self.depleted:
            raise Rejected("Empuxo inesperado antes da separação")
        return "guide"
