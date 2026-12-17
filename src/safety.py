"""Advisory decisions only. No simulator references."""
import re

from .postflight import number
from .recovery import mapping, predict, recovery

LEVELS = ["NORMAL", "UNKNOWN", "CAUTION", "WARNING", "CRITICAL"]
KINEMATICS = "mean_altitude surface_altitude speed vertical_speed horizontal_speed".split()
CHANNELS = KINEMATICS + "static_pressure dynamic_pressure atmosphere_density mach pitch heading roll".split()


def regressed(old, row):
    return any(a is not None and b is not None and b < a for a, b in
               ((number(old, k), number(row, k)) for k in ("ut", "met")))


class SafetyManager:
    def __init__(self):
        self.previous = {}
        self.separated = False

    def observe(self, row):
        previous = self.previous
        self.previous = row
        if regressed(previous, row) or previous.get("session") != row.get("session"):
            self.separated = False
            return regressed(previous, row)
        mass, before = number(row, "mass"), number(previous, "mass")
        if (mass and before and mass < .9*before and row.get("situation") == "flying"
                and number(row, "current_stage") is not None and number(previous, "current_stage") is not None
                and number(row, "current_stage") < number(previous, "current_stage")):
            self.separated = True
        return False


def assess(row, info=None, separated=False, phase="recording"):
    info = info or {}
    alerts = []

    def warn(level, cause, evidence, action, quality="observação"):
        alerts.append(dict(level=level, cause=cause, evidence=evidence, action=action, quality=quality))

    if phase != "recording":
        warn("UNKNOWN", "Dados suspensos", phase, "Revalidação do vínculo", "sem amostra atual")
        return dict(level="UNKNOWN", state="UNKNOWN", devices=[], alerts=alerts, estimate={}, checks={}, info={})
    situation = row.get("situation")
    values = {k: number(row, k) for k in CHANNELS}
    vz, h = values["vertical_speed"], values["surface_altitude"]
    descending = situation == "flying" and vz is not None and vz < -1
    delayed = set(str(row.get("stale", "")).split("|"))
    suspect = delayed.intersection(("mean_altitude", "surface_altitude")) if descending else set()
    if descending and "vertical_speed" in delayed and "speed" in delayed:
        suspect.update(("vertical_speed", "speed"))
    gaps = [k for k in KINEMATICS if values[k] is None or k in suspect]
    if gaps or not situation or number(row, "ut") is None:
        warn("UNKNOWN", "Telemetria incompleta", ", ".join(gaps) or "UT / situação",
             "Validação no KSP", "ausente ou sem renovação")
    state, devices = recovery(row, info, separated)
    estimate = predict(row, state, info) if not gaps else {}
    if state == "FAILED":
        warn("CRITICAL", "Perda de recuperação", f"massa {row.get('mass')} kg / {len(devices)} dispositivos",
             "Prioridade máxima à tripulação", "inferência")
    if descending:
        if state == "FULLY_DEPLOYED" and -vz > 12:
            warn("CAUTION", "Desaceleração em curso ou insuficiente", f"{vz:.1f} m/s",
                 "Confirmação de estabilização vertical", "referência experimental")
        if state == "ARMED" and any(d["pressure_ok"] and d["below_full"] for d in devices):
            warn("WARNING", "Envelope atingido sem abertura confirmada", "Pressão e AGL",
                 "Verificação do paraquedas no KSP")
        if not devices or any(d["state"] in (None, "stowed", "cut") for d in devices):
            warn("WARNING", "Recuperação pendente", f"{state} · {vz:.1f} m/s",
                 "Conferência imediata de separação e Safe no KSP", "estado parcial" if not devices else "observação")
        if any(d.get("safe") in ("risky", "unsafe") and d["state"] == "stowed" for d in devices):
            warn("WARNING", "Envelope desfavorável", "KSP Risky / Unsafe", "Reavaliação visual no KSP")
        if state != "FULLY_DEPLOYED" and h is not None:
            margin = estimate.get("margin")
            if h < 500 or (margin is not None and margin <= 0):
                warn("CRITICAL", "Reserva de altura insuficiente", f"{h:.0f} m AGL · {vz:.1f} m/s",
                     "Contingência manual da tripulação", "limite experimental")
            elif h < 2000 or (margin is not None and margin < 1000):
                warn("WARNING", "Abertura completa não confirmada", f"{h:.0f} m AGL", "Revisão urgente da recuperação")
        if state == "FULLY_DEPLOYED" and h is not None and h < 100 and -vz > 12:
            warn("CRITICAL", "Descida rápida perto do solo", f"{h:.0f} m AGL · {vz:.1f} m/s",
                 "Contingência manual", "limite experimental")
        if info.get("atmosphere") is False:
            warn("WARNING", "Sem atmosfera", str(row.get("body")), "Recuperação alternativa necessária")
        if info.get("retro") is not None and info["retro"] > 1.57:
            warn("CAUTION", "Desalinhamento retrógrado", f"{info['retro']:.2f} rad", "Revisão da orientação prevista")
    charge = number(mapping(row.get("resources")), "ElectricCharge")
    if charge is not None and charge <= 0:
        warn("WARNING", "Energia esgotada", f"{charge} EC", "Conferência do controle disponível")
    for thermal in info.get("hot", [info.get("thermal", {})]):
        for key, limit in (("temperature", "limit"), ("skin", "skin_limit")):
            t, maximum = number(thermal, key), number(thermal, limit)
            if maximum and t is not None and t >= .9*maximum:
                warn("CRITICAL" if t >= maximum else "WARNING", "Limite térmico próximo",
                     f"{thermal.get('name')} · {key} {t:.0f}/{maximum:.0f} K", "Revisão térmica da trajetória",
                     f"última leitura · {thermal.get('age', 0)} s no ciclo")
    q = values["dynamic_pressure"]
    if q is not None and q > info.get("q_limit", 100000):
        warn("CAUTION", "Pressão dinâmica elevada", f"{q:.0f} Pa", "Revisão do limite estrutural", "referência experimental")
    if descending and info.get("control") in ("none", "partial"):
        warn("WARNING", "Controle degradado", info["control"], "Revisão da autoridade disponível")
    if situation == "flying" and (charge is None or number(row, "mass") is None):
        warn("UNKNOWN", "Energia ou massa indisponível", "EC / kg", "Validação do inventário", "incompleta")
    if situation == "flying" and info.get("comm") is False:
        warn("CAUTION", "Comunicação indisponível", "Comms.can_communicate", "Revisão do enlace da nave")
    if situation == "flying" and state == "UNKNOWN" and not alerts:
        warn("UNKNOWN", "Prontidão não verificada", "Safe ou estado N/D", "Verificação no KSP", "incompleta")
    alerts.sort(key=lambda a: LEVELS.index(a["level"]), reverse=True)
    checks = {
        "Missão": bool(re.fullmatch(r"ASA-(?:[0-9]{3}|[1-9][0-9]{3,})", str(row.get("mission")))),
        "Veículo e revisão": bool(row.get("vessel") and row.get("revision") and (number(row, "mass") or 0) > 0),
        "Propulsão": info.get("propulsion"),
        "Energia": charge > 0 if charge is not None else None,
        "Controle": info["control"] == "full" if info.get("control") else None,
        "Comunicação": info.get("comm"),
        "Telemetria": not gaps and number(row, "ut") is not None and situation == "pre_launch",
        "Paraquedas": (bool(devices) and info.get("atmosphere") is True and
                       all(d["state"] == "stowed" and (number(d, "agl") or 0) > 0
                           and number(d, "atm") is not None and d["atm"] >= 0 for d in devices))
                       if info.get("inventory") else None,
    }
    return dict(level=alerts[0]["level"] if alerts else "NORMAL", alerts=alerts, devices=devices,
                state=state, estimate=estimate, info=info, checks=checks, separated=separated,
                channels=values, charge=charge)
