"""Leituras passivas e diagnóstico independente da interface."""
from datetime import datetime
import json
import math
from typing import Protocol

from . import asa
from .postflight import events, number


class SampleObserver(Protocol):
    """Entrada para análise futura, sem referência ao jogo."""
    def __call__(self, sample: dict) -> None: ...


def scalar(row, key):
    raw = row.get(key)
    if raw in (None, ""):
        return "N/D"
    if key == "acceleration":
        try:
            vector = json.loads(raw)
            if not isinstance(vector, list) or len(vector) != 3:
                return "inválido"
            if None in vector:
                return "N/D"
            raw = math.hypot(*vector)
        except (ValueError, TypeError, OverflowError):
            return "inválido"
    value = number({key: raw}, key)
    limits = {"pitch": (-90, 90), "roll": (-180, 180), "heading": (0, 360),
              "throttle": (0, 1)}
    if value is None or (key in limits and not limits[key][0] <= value <= limits[key][1]):
        return "inválido"
    if key in ("mass", "speed", "thrust", "twr", "current_stage") and value < 0:
        return "inválido"
    if key == "throttle":
        return f"{value:.1%}"
    return f"{value:,.2f}" if key != "current_stage" else str(value).removesuffix(".0")


def resources(row):
    try:
        values = json.loads(row.get("resources") or "{}")
        return "    ".join(f"{k}  {scalar(values, k)}" for k in values.keys()) or "N/D"
    except (ValueError, AttributeError, TypeError):
        return "inválido"


def diagnose(rows):
    previous, lines = {}, []
    gaps = incomplete = invalid = 0
    last = charge = utc = None
    for row in rows:
        messages = events(previous, row)
        if row.get("events"):
            messages = [row["events"]]
        try:
            current_utc = datetime.fromisoformat(row["utc"]).timestamp()
        except (ValueError, KeyError, TypeError, OSError):
            current_utc = None
        if utc is not None and current_utc is not None and current_utc-utc > 2:
            messages.append(f"sem atualização por {current_utc-utc:.3f} s UTC · causa desconhecida")
        utc = current_utc
        ut = number(row, "ut")
        if last is not None and ut - last > .5:
            gaps += 1
            messages.append(f"lacuna {ut-last:.2f} s UT")
        last_ut, last = last, ut
        keys = [*asa.FIELDS, "twr"]
        if row.get("version") != asa.VERSION and "throttle" not in row:
            keys.remove("throttle")
        missing = set(filter(None, (row.get("missing") or "").split("|")))
        missing.update(k for k in keys if row.get(k) in ("", None))
        if missing:
            incomplete += 1
            messages.append("ausentes " + ", ".join(sorted(missing)))
        bad = [k for k in keys if k not in ("angular_velocity", "situation")
               and scalar(row, k) == "inválido"]
        try:
            current = number(json.loads(row.get("resources") or "{}"), "ElectricCharge")
        except (ValueError, TypeError, AttributeError):
            current = None
        if (row.get("situation") == "landed" and charge is not None and current is not None
                and last_ut is not None and 0 < ut - last_ut <= .5 and charge-current >= 10):
            messages.append(f"verificar ElectricCharge {charge:.2f} → {current:.2f}")
        charge = current
        if "inválido" in resources(row):
            bad.append("resources")
        if bad:
            invalid += 1
            messages.append("inválidos " + ", ".join(bad))
        lines.append(f"UT {ut:.2f}  ·  MET {scalar(row,'met')}   " + " | ".join(messages)
                     if messages else "")
    return (f"{len(rows)} amostras   /   {gaps} lacunas   /   {incomplete} incompletas"
            f"   /   {invalid} com erros", lines)


def contract_snapshot(sc):
    def read(obj, field, fallback="N/D"):
        try:
            value = getattr(obj, field)
            return fallback if value is None or value == "" else value
        except (AttributeError, asa.RemoteError):
            return fallback

    def objectives(items, depth=0):
        if items is None:
            yield "Objetivos indisponíveis"
            return
        for item in items:
            done, failed = read(item, "completed"), read(item, "failed")
            status = ("objetivo concluído" if done is True else "falhou" if failed is True else
                      "pendente" if done is False and failed is False else "N/D")
            yield "    " * depth + f"[{status}] {read(item,'title')}  {read(item,'notes')}"
            yield from objectives(read(item, "children", None), depth+1)

    balances = [str(read(sc, field)) for field in ("funds", "science", "reputation")]
    lines = []
    active = read(read(sc, "contract_manager"), "active_contracts", None)
    if active is None:
        lines.append("Contratos indisponíveis nesta cena ou campanha")
    elif not active:
        lines.append("Nenhum contrato ativo")
    for c in active or []:
        lines.extend(["", str(read(c, "title")), str(read(c, "synopsis")), str(read(c, "notes")),
                      *objectives(read(c, "parameters", None)),
                      f"Recompensa prevista em caso de conclusão   ·   fundos {read(c,'funds_completion')}   ·   "
                      f"ciência {read(c,'science_completion')}   ·   "
                      f"reputação {read(c,'reputation_completion')}"])
    return {"balances": balances, "text": "\n".join(lines).strip()}


def contracts(sc):
    snapshot = contract_snapshot(sc)
    funds, science, reputation = snapshot["balances"]
    return (f"Fundos  {funds}     Ciência  {science}     Reputação  {reputation}\n"
            + snapshot["text"])


def query_contracts():
    with asa.krpc.connect(name="ASA Contratos", address="127.0.0.1", port=50000,
                          timeout=3, stall_timeout=8) as conn:
        return contract_snapshot(conn.space_center)
