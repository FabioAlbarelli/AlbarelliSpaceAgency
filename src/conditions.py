"""Manual local criteria. No contract acceptance or actuation."""
import json
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Condition(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid", allow_inf_nan=False)
    component: str = Field(min_length=1, max_length=120)
    body: str = Field(min_length=1, max_length=70)
    situation: str = Field(pattern="^(flight|ground)$")
    low: float | None = None
    high: float | None = None
    slow: float | None = Field(default=None, ge=0)
    fast: float | None = Field(default=None, ge=0)
    note: str = Field(default="", max_length=600)

    @model_validator(mode="after")
    def ordered(self):
        for a, b in ((self.low,self.high), (self.slow,self.fast)):
            if a is not None and b is not None and a>b:
                raise ValueError("Intervalo invertido")
        return self


DEFAULTS = [
    Condition(component="LV-T45 Swivel", body="Kerbin", situation="flight",
              low=57000, high=63000, slow=210, fast=400),
    Condition(component="TD-12 Decoupler", body="Kerbin", situation="ground",
              note="Acionar pela sequência de estágios em solo. Verificar no jogo."),
]


def load(data):
    path = data/"conditions.json"
    if not path.exists():
        return DEFAULTS
    return [Condition.model_validate(item) for item in json.loads(path.read_text(encoding="utf8"))]


def save(data, items):
    data.mkdir(exist_ok=True)
    tmp = data/(uuid4().hex+".tmp")
    try:
        tmp.write_text(json.dumps([item.model_dump() for item in items], ensure_ascii=False), encoding="utf8")
        tmp.replace(data/"conditions.json")
    finally:
        tmp.unlink(missing_ok=True)
