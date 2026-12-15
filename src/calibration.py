"""Read-only historical diagnostics and opt-in retrospective calibration."""
from hashlib import sha256
from .atmosphere import interpolate
import csv
from datetime import datetime
from math import isfinite, radians, sin, cos, asin, sqrt
from statistics import median

KEYS = ("ut","met","speed","mean_altitude","vertical_speed","dynamic_pressure","mass","thrust","latitude","longitude")


def valid(row, keys):
    stale = set((row.get("stale") or "").split("|"))
    try:
        return (not stale.intersection(keys) and not row.get("missing")
                and all(isfinite(float(row[k])) for k in keys))
    except (KeyError, ValueError, TypeError):
        return False


def contiguous(a,b):
    try:
        ut = float(b["ut"])-float(a["ut"])
        dt = float(b["met"])-float(a["met"])
        utc = (datetime.fromisoformat(b["utc"])-datetime.fromisoformat(a["utc"])).total_seconds()
        return 0 < ut <= .5 and 0 < utc <= .5 and abs(dt-ut) < .03
    except (ValueError, TypeError, KeyError):
        return False


def distance(first,last,radius):
    lat,lon = (radians(float(first[k])) for k in ("latitude","longitude"))
    a,b = (radians(float(last[k])) for k in ("latitude","longitude"))
    return 2*radius*asin(sqrt(min(1,sin((a-lat)/2)**2+cos(a)*cos(lat)*sin((b-lon)/2)**2)))


def analyze(path, world, reference_area=.4):
    with path.open(encoding="utf-8-sig") as file:
        rows = [x for x in csv.DictReader(file) if x["situation"]=="flying"]
    if not rows or not any(float(r.get("vertical_speed") or 0)>1 for r in rows):
        return None
    candidates = [x for x in rows if valid(x,("mean_altitude","met","latitude","longitude"))]
    if not candidates:
        return None
    peak = max(candidates,key=lambda x:float(x["mean_altitude"]))
    up = rows[:rows.index(peak)+1]
    burn = sum(float(b["met"])-float(a["met"]) for a,b in zip(up,up[1:])
               if contiguous(a,b) and valid(a,("thrust","met")) and float(a["thrust"])>0)
    result = dict(apex=float(peak["mean_altitude"]),time=float(peak["met"]),
                  distance=distance(up[0],peak,world.radius),burn=burn)
    for k in ("speed","vertical_speed","dynamic_pressure"):
        result[k] = max((float(x[k]) for x in up if valid(x,(k,))),default=None)
    estimates,errors = [],[]
    for start in range(0,len(up)-5,5):
        chunk = up[start:start+6]
        if (chunk[0]["version"]=="0.1.0" or any(not valid(x,KEYS+("pitch",)) for x in chunk)
                or not all(contiguous(a,b) for a,b in zip(chunk,chunk[1:]))):
            continue
        seq = [{k:float(x[k]) for k in KEYS+("pitch",)} for x in chunk]
        if (min(x["dynamic_pressure"] for x in seq)<2000 or min(x["vertical_speed"] for x in seq)<40 or min(x["speed"] for x in seq)<=0
                or min(x["thrust"] for x in seq)<10000 or min(x["mass"] for x in seq)<=0
                or any(not 0 <= a["mass"]-b["mass"] <= 25 for a,b in zip(seq,seq[1:]))):
            continue
        def terms(x):
            r = world.radius+x["mean_altitude"]
            free = x["thrust"]*sin(radians(x["pitch"]))/x["mass"]-world.mu/r**2
            weight = x["dynamic_pressure"]*x["vertical_speed"]/(x["mass"]*x["speed"])
            return free,weight
        impulse = factor = 0
        for a,b in zip(seq,seq[1:]):
            dt = b["met"]-a["met"]
            fa,wa = terms(a)
            fb,wb = terms(b)
            impulse += dt*(fa+fb)/2
            factor += dt*(wa+wb)/2
        actual = seq[-1]["vertical_speed"]-seq[0]["vertical_speed"]
        estimates.append((impulse-actual)/factor)
        errors.append(impulse-reference_area*factor-actual)
    return dict(result,windows=len(errors),cd_area=median(estimates) if estimates else None,
                rms=sqrt(sum(x*x for x in errors)/len(errors)) if errors else None)

def residuals(rows, prediction, until):
    """Compare continuous prediction to accepted observations at their MET."""
    from bisect import bisect_right
    rows = list(rows)
    series = prediction["rows"]
    timeline = [r["met"] for r in series]
    output = {}
    for key in ("mean_altitude","speed","vertical_speed","dynamic_pressure","mass","thrust"):
        errors = []
        for x in rows:
            if x["situation"] != "flying" or not valid(x,(key,"met")):
                continue
            t = float(x["met"])
            j = bisect_right(timeline,t)
            if t > until or not 0 < j < len(series):
                continue
            a,b = series[j-1:j+1]
            fraction = (t-a["met"])/(b["met"]-a["met"])
            errors.append(a[key]+fraction*(b[key]-a[key])-float(x[key]))
        if errors:
            output[key] = dict(count=len(errors),bias=sum(errors)/len(errors),
                               rms=sqrt(sum(x*x for x in errors)/len(errors)))
    return output

def reconstructed(folder, world):
    """Experimental lower atmosphere for stock Kerbin only."""
    if folder is None:
        raise ValueError("Histórico local ausente")
    path = folder/"ASA-003_30928dd5c723492ca45d254a8591a168.csv"
    if (world.name!="Kerbin" or world.radius!=600000 or world.top!=70000
            or tuple(x[0] for x in world.profile)!=(0,17500,35000,52500,70000) or not path.is_file() or path.is_symlink()):
        raise ValueError("Requer perfil esparso de Kerbin e histórico ASA-003 local")
    bins = {}
    fields = ("mean_altitude","speed","vertical_speed","dynamic_pressure","static_pressure")
    with path.open(encoding="utf-8-sig") as stream:
        prev = None
        for r in csv.DictReader(stream):
            if r["situation"]!="flying" and prev is None:
                continue
            if (r["situation"]!="flying" or r["current_stage"]!="2" or r["body"]!="Kerbin"
                    or r["session"]!="30928dd5c723492ca45d254a8591a168"):
                break
            last,prev = prev,r
            if last is None or not contiguous(last,r) or not valid(r,fields):
                continue
            h,v,z,q,p = (float(r[k]) for k in fields)
            if 0<h<17500 and v>100 and min(q,p,z)>0:
                bins.setdefault(int(h//500),[]).append((h,2*q/v**2,p))
    nodes = sorted(tuple(map(median,zip(*group))) for group in bins.values() if len(group)>=2)
    if len(nodes)<25 or nodes[-1][0]<16000:
        raise ValueError("Cobertura insuficiente da ASA-003")
    base = (world.profile[0],*nodes,*world.profile[1:])
    profile = tuple((h,*interpolate(base,h,"log")) for h in range(0,70001,1750))
    return profile,dict(source="ASA-003",sha256=sha256(path.read_bytes()).hexdigest(),
                        bins=len(nodes),span=[nodes[0][0],nodes[-1][0]])
