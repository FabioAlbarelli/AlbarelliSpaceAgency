"""Local prediction storage and conversion of inspection schema 1 to SI."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
from math import radians, sqrt
from pathlib import Path
import re
import subprocess
import sys
from threading import Lock
from typing import Literal
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .dynamics import World, Craft, Scenario, validate
from .predictor import VERSION
from .comparison import compare
from .calibration import reconstructed
from .library import series


class Request(BaseModel):
    interpolation: Literal["log","linear","monotone"] = "log"
    calibration: Literal["inspection","asa003"] = "inspection"
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    profile: str
    body: str
    mode: Literal["vertical","inclined","orbit"] = "vertical"
    height: float = Field(default=70, ge=0, le=1e10)
    latitude: float = Field(default=0, ge=-90, le=90)
    longitude: float = Field(default=0, ge=-180, le=180)
    heading: float = Field(default=90, ge=0, le=360)
    circular: bool = False
    speed: float = Field(default=0, ge=0, le=1e6)
    vertical: float = Field(default=0, ge=-1e6, le=1e6)
    duration: float = Field(default=180, ge=1, le=86400)
    step: float = Field(default=.5, ge=.02, le=30)
    power: float = Field(default=1, ge=0, le=1)
    second: float = Field(default=1, ge=0, le=1)
    switch: float = Field(default=1e6, gt=0)
    cutoff: float = Field(default=1e6, gt=0)
    tilt: float = Field(default=0, ge=0, le=90)
    turn: float = Field(default=10, ge=0)
    cd: float = Field(default=.4, ge=0, le=10)
    area: float = Field(default=1, gt=0, le=1e4)
    separation: float = Field(default=1e6, gt=0)
    discard: float = Field(default=0, ge=0)
    next_area: float = Field(default=1, gt=0)
    gamma: float = Field(default=0, ge=0, le=2)
    accessible: float = Field(default=1, ge=0, le=1)


def val(data,key):
    return data.get(key,{}).get("value")


def required(data,key):
    value = val(data,key)
    if value is None:
        raise ValueError("Dado indisponível · "+key)
    return value


def freeze(record, req, data=None):
    planet = record["catalog"][req.body]
    body = planet["physical"]
    air = required(body,"has_atmosphere")
    top = required(body,"atmosphere_depth") if air else 0
    warnings = ["Massa pontual, atmosfera em rotação com o corpo e Cd por configuração. Sem terreno, sustentação, calor ou recuperação."]
    profile = []
    for point in planet["profile"]:
        h = required(point,"altitude")
        if h < 0:
            continue
        density = val(point,"atmospheric_density_at_position")
        if density is None:
            density = required(point,"density_at")
            warnings.append("Densidade aproximada por altitude.")
        profile.append((h,density,required(point,"pressure_at")))
    if air and len(profile)<10:
        warnings.append("Perfil atmosférico esparso. Repita a inspeção detalhada.")
    rotation = val(body,"angular_velocity")
    omega = -rotation[1] if rotation and rotation[1] is not None else required(body,"rotational_speed")
    world = World(req.body,required(body,"equatorial_radius"),required(body,"gravitational_parameter"),
                  omega,top,tuple(profile),req.interpolation)
    source = dict(source="inspection",id=req.profile)
    if req.calibration=="asa003":
        profile,source = reconstructed(data,world)
        world = World(world.name,world.radius,world.mu,omega,top,profile,req.interpolation)
        warnings.append("Retrospectivo · densidade inferida por q e velocidade da ASA-003 abaixo de 17,5 km. Acima, perfil reamostrado.")
    v = record["vehicle"]
    summary = v["summary"]
    motors = [i for i in v["components"] if i["engine"]]
    swivel = any("swivel" in str(val(i["part"],"title")).lower() or
                 val(i["part"],"name")=="liquidEngine2.v2" for i in motors)
    mass = required(summary,"mass")
    config = {"motors":[{"title":val(i["part"],"title"),"active":val(i["engine"],"active"),
                          "stage":val(i["part"],"stage"),"type":val(i["engine"],"propulsion"),
                          "propellants":val(i["engine"],"propellant_names")} for i in motors]}
    if req.mode == "orbit":
        craft = Craft(mass,0,0,0,0,0,stage=val(summary,"current_stage") or 0,swivel=swivel)
        warnings.append("Balística sem propulsão. Velocidades iniciais inerciais.")
    else:
        if any(issue["call"].endswith((".engine", ".all")) for issue in record.get("issues", [])):
            raise ValueError("Inventário incompleto. Repita a inspeção antes da previsão propulsada")
        if len(motors)!=1:
            raise ValueError("Selecione um perfil com um único motor e alimentação conhecida")
        motor = motors[0]["engine"]
        kind = required(motor,"modulation")
        if "indeterminada" in kind or "independente" in kind:
            raise ValueError("Modulação do motor não caracterizada")
        stock = required(summary,"propellant_mass")
        dry = required(summary,"dry_mass")
        if stock > mass-dry+.01 or val(motor,"has_fuel") is False:
            raise ValueError("Verifique as massas e a disponibilidade de combustível")
        config.update(dry=dry,stock=stock,other_mass=mass-dry-stock,modulation=kind)
        home = record["catalog"][record["context"]["body"]]
        ref = next((val(p,"pressure_at") for p in home["profile"] if val(p,"altitude")==0),None)
        if (ref is None or ref <= 0) and val(home["physical"],"has_atmosphere"):
            raise ValueError("Pressão de referência ausente")
        if air and not ref:
            raise ValueError("Motor sem referência atmosférica")
        altitude = val(summary,"mean_altitude")
        if altitude is not None and altitude>500 and ref:
            raise ValueError("Use uma inspeção próxima à superfície para a referência de propulsão")
        isp = required(motor,"specific_impulse")
        vacuum = val(motor,"vacuum_specific_impulse")
        if not vacuum:
            warnings.append("Isp no vácuo ausente. Mantido Isp de referência.")
        craft = Craft(mass,stock*req.accessible,required(motor,"available_thrust"),isp,
                      vacuum or isp,ref or 0,"Fixo" in kind,
                      required(motors[0]["part"],"stage"),swivel)
        warnings.append("Ignição hipotética em t=0. Fração acessível declarada, sem simular tubulações ou mistura.")
        warnings.append("Isp linear entre vácuo e pressão ASL do corpo de origem, aproximada para o motor inspecionado.")
    if req.gamma == 0:
        warnings.append("Mach indisponível sem razão de calores específicos.")
    elif req.gamma <= 1:
        raise ValueError("Use γ maior que 1 ou zero para omitir Mach")
    if req.discard and req.separation > req.duration:
        raise ValueError("Informe o instante de separação dentro do horizonte")
    if req.separation <= req.duration and not req.discard:
        raise ValueError("Declare a massa descartada na separação")
    if req.step>1 and req.mode!="orbit":
        raise ValueError("Use passo de até 1 s em voo propulsado")
    values = req.model_dump(exclude={"profile","body","accessible","circular","calibration","interpolation"})
    if req.circular:
        if req.mode != "orbit" or req.vertical:
            raise ValueError("Órbita circular exige cenário orbital e velocidade radial zero")
        values["speed"] = sqrt(world.mu/(world.radius+req.height))
    for key in ("heading","tilt","latitude","longitude"):
        values[key] = radians(values[key])
    scenario = Scenario(**values)
    validate(world,craft,scenario)
    if req.duration/req.step>10000:
        raise ValueError("Reduza a duração ou aumente o passo")
    return dict(world=asdict(world),craft=asdict(craft),scenario=asdict(scenario),
                calibration=dict(version=VERSION,cd_area=req.cd*req.area,stage=craft.stage,
                                 levels=len(profile),method=req.interpolation,
                                 temperatures=[val(p,"temperature_at") for p in planet["profile"]],
                                 measured_grid=[val(p,"altitude") for p in planet["profile"]],**source),
                assumptions=list(dict.fromkeys(warnings)),configuration=config,
                origin=dict(record["context"],inspection_utc=record["utc"]),request=req.model_dump())


def documents(folder):
    for path in sorted(folder.glob("*.json"),reverse=True):
        if path.is_symlink():
            continue
        try:
            item = json.loads(path.read_text(encoding="utf8"))
            if item.get("schema")==1:
                yield path.stem,item
        except (ValueError,OSError,AttributeError):
            continue


def run_worker(config):
    # A separate, bounded CPU job leaves the collector's interpreter available.
    child = subprocess.run([sys.executable,"-X","utf8","-m","src.offline"],
                           cwd=Path(__file__).resolve().parents[1], input=json.dumps(config),
                           capture_output=True, encoding="utf8", timeout=90,
                           creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if child.returncode:
        raise ValueError("Falha numérica. Revise configuração e passo.")
    result = json.loads(child.stdout)
    if "error_message" in result:
        raise ValueError(result["error_message"])
    return result


def save(folder,config,result):
    folder.mkdir(exist_ok=True,parents=True)
    uid = uuid4().hex
    data = dict(id=uid,created=datetime.now(timezone.utc).isoformat(),schema=1,
                version=VERSION,inputs=config,result=result)
    tmp = folder/(uid+".tmp")
    try:
        tmp.write_text(json.dumps(data,allow_nan=False,ensure_ascii=False),encoding="utf8")
        target = folder/(uid+".json")
        if sys.platform=="win32":
            tmp.rename(target)  # Windows refuses an existing destination.
        else:
            target.hardlink_to(tmp)
    finally:
        tmp.unlink(missing_ok=True)
    return data


def routes(app,data):
    folder = data/"forecasts"
    gate = Lock()

    @app.get("/api/forecasts")
    def index():
        profiles = [dict(id=k,utc=i["utc"],context=i["context"],bodies=list(i["catalog"]))
                    for k,i in documents(data/"inspections")]
        runs = [dict(id=k,version=i["version"],created=i["created"],body=i["inputs"]["world"]["name"],
                     mode=i["inputs"]["scenario"]["mode"],vessel=i["inputs"]["origin"]["vessel"])
                for k,i in documents(folder)]
        return dict(profiles=profiles,runs=sorted(runs,key=lambda r:r["created"],reverse=True))

    @app.get("/api/forecasts/{uid}")
    def retrieve(uid: str):
        path = folder/(uid+".json")
        if not re.fullmatch("[0-9a-f]{32}",uid) or path.is_symlink() or not path.is_file():
            raise HTTPException(404)
        return json.loads(path.read_text(encoding="utf8"))

    @app.get("/api/forecasts/{uid}/compare/{flight}")
    def comparison(uid: str, flight: str, start: float=0, end: float | None=None):
        run = retrieve(uid)
        record = series(data)[0].get(flight)
        if not record:
            raise HTTPException(404,"Histórico ausente")
        try:
            return compare(run,record[1],start,end)
        except ValueError as exc:
            raise HTTPException(422,str(exc)) from exc

    @app.post("/api/forecasts")
    def create(req: Request):
        if not gate.acquire(False):
            raise HTTPException(409,"Já existe uma simulação em andamento")
        try:
            record = next((v for k,v in documents(data/"inspections") if k==req.profile),None)
            if not record or req.body not in record["catalog"]:
                raise HTTPException(404,"Perfil ou corpo ausente")
            config = freeze(record,req,data)
            result = run_worker(config)
            return save(folder,config,result)
        except (ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:
            raise HTTPException(422,str(exc) if isinstance(exc,ValueError) else "Dados incompletos ou limite de tempo")
        finally:
            gate.release()
