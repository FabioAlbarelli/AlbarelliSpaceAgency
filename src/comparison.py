"""Offline matched samples. Only the simulated series is interpolated."""
from bisect import bisect_right
from collections import Counter
from math import isfinite, sqrt
from .calibration import contiguous, distance

CHANNELS = ("mean_altitude","speed","vertical_speed","dynamic_pressure","mass","thrust","twr","distance")
DEFAULTS = {"burn":.5,"speed":5,"mean_altitude":10,"apogee_time":5,"dynamic_pressure":20,"coverage":95}


def number(row,key):
    try:
        x = float(row[key])
        if isfinite(x):
            return x
    except (TypeError,KeyError,ValueError):
        pass
    return None


def usable(row,key):
    if key in (row.get("stale") or "").split("|") or key in (row.get("missing") or "").split("|"):
        return None
    x = number(row,key)
    if key in ("speed","mass","dynamic_pressure","twr","thrust") and x is not None and x<0:
        return None
    return x


def coords(x):
    a,b = usable(x,"latitude"),usable(x,"longitude")
    return a is not None and b is not None and abs(a)<=90 and abs(b)<=180


def segments(rows):
    """Anchor at the first flying record. Never carry a fit across separation."""
    flying = [i for i,r in enumerate(rows) if r.get("situation")=="flying"]
    if not flying:
        raise ValueError("Sem voo registrado")
    i = flying[0]
    first = rows[i]
    base = first.get("current_stage")
    boundary = None
    events = []
    prev = first
    for j,r in enumerate(rows[i:],i):
        t = number(r,"met")
        if t is None:
            continue
        if j>i and not contiguous(prev,r):
            events.append(dict(time=t,name="Intervalo UTC, UT ou MET irregular"))
        a,b = prev.get("current_stage"),r.get("current_stage")
        if a!=b:
            events.append(dict(time=t,name=f"Estágio {a} → {b}"))
        before,after = number(prev,"mass"),number(r,"mass")
        if boundary is None and (b!=base or r.get("session")!=first.get("session")
                or any(r.get(k)!=first.get(k) for k in ("body","vessel","revision"))
                or r.get("situation")!="flying" or (before and after and abs(after/before-1)>.1)):
            boundary = t
        prev = r
    return i,boundary,events


def sample(series,times,t,key):
    j = bisect_right(times,t)
    if not j or t>times[-1]:
        return None
    a = series[j-1]
    if t==times[j-1]:
        return a[key]
    b = series[j]
    if key in ("thrust","twr") and (a["throttle"]!=b["throttle"]):
        return a[key]
    return a[key]+(b[key]-a[key])*(t-times[j-1])/(times[j]-times[j-1])


def compare(run,rows,start=0,end=None):
    config = run["inputs"]
    result = run["result"]
    series = result["rows"]
    times = [r["met"] for r in series]
    end = times[-1] if end is None else end
    if not (0 <= start < end and isfinite(end)):
        raise ValueError("Intervalo MET inválido")
    index,boundary,events = segments(rows)
    first = rows[index]
    if (config["scenario"]["mode"]=="orbit" or
            number(first,"current_stage")!=config["craft"]["stage"]):
        raise ValueError("Fase ou estágio inicial incompatível")
    if first["body"] != config["world"]["name"]:
        raise ValueError("Corpos incompatíveis")
    planned = config["scenario"]["separation"]
    limit = min(boundary if boundary is not None else float("inf"),planned)
    if first["vessel"]!=config["origin"]["vessel"] or first.get("revision")!=config["origin"].get("revision"):
        raise ValueError("Veículo ou revisão incompatível")
    origin = rows[index-1] if index and coords(rows[index-1]) else first
    events.extend(dict(name="A · "+e["name"],time=e["time"]) for e in result.get("events",[]))
    compatible = []
    diffs,history = [],[]
    rejected = Counter()
    errors = {k:[] for k in CHANNELS}
    observed = {k:[] for k in CHANNELS}
    previous = None
    for r in rows[index:]:
        t = usable(r,"met")
        if t is None or t < start or t > end:
            rejected["Fora do intervalo ou MET inválido"] += 1
            continue
        gap = previous is not None and not contiguous(previous,r)
        previous = r
        point = dict(met=t,ut=number(r,"ut"),gap=int(gap or t==boundary),stale=r.get("stale",""))
        for k in CHANNELS[:-1]:
            point[k] = number(r,k) if k=="mass" and "mass" in point["stale"].split("|") else usable(r,k)
        point["distance"] = distance(origin,r,config["world"]["radius"]) if coords(origin) and coords(r) else None
        history.append(point)
        if t>=limit or t>times[-1]:
            rejected["Configuração diferente ou fora da previsão"] += 1
            continue
        if point["ut"] is None:
            rejected["UT inválida"] += 1
            continue
        compatible.append(r)
        diff = dict(met=t,ut=point["ut"],gap=int(gap))
        for k in CHANNELS:
            actual = usable(point,k) if k=="distance" else usable(r,k)
            if actual is None:
                continue
            delta = sample(series,times,t,k)-actual
            diff[k] = delta
            errors[k].append(delta)
            observed[k].append((actual,t))
        diffs.append(diff)
    if not history:
        raise ValueError("Sem amostras no intervalo")
    metrics = {}
    def add(k,a,b):
        metrics[k] = dict(predicted=a,observed=b)
    for k in ("speed","dynamic_pressure"):
        if observed[k]:
            a,t = max(observed[k])
            candidates = [(s[k],s["met"]) for s in series if start<=s["met"]<=end and s["met"]<limit]
            if not candidates:
                continue
            b,u = max(candidates)
            add(k,b,a)
            add(k+"_time",u,t)
    # Global event tolerances only when the event is bracketed on both curves.
    def in_range(t):
        return t is not None and start<=t<=end and t<limit
    if observed["mean_altitude"]:
        peak,t = max(observed["mean_altitude"])
        ap = result["summary"]["apogee_time"]
        if in_range(ap) and observed["mean_altitude"][0][1]<t<observed["mean_altitude"][-1][1]:
            add("apogee_time",ap,t)
            add("mean_altitude",result["summary"]["mean_altitude"],peak)
    if start==0 and compatible:
        ignition = next((i for i,r in enumerate(compatible) if (usable(r,"thrust") or 0)>0),None)
        if ignition is not None:
            off = next((i for i,r in enumerate(compatible) if i>ignition and usable(r,"thrust")==0),None)
            if off is not None:
                a,b = (number(compatible[i],"met") for i in (ignition,off))
                events.extend([dict(time=a,name="B · primeiro empuxo"),dict(time=b,name="B · primeiro zero")])
                burning = compatible[ignition:off]
                good = sum(all(usable(r,k) is not None for k in ("thrust","mass","speed","mean_altitude","dynamic_pressure")) for r in burning)
                if b>a:
                    add("coverage",100,min(100,100*good/max(len(burning),round((b-a)*5))))
                    if in_range(result["summary"]["burn"]):
                        add("burn",result["summary"]["burn"],b-a)
    stats = {k:dict(n=len(v),excluded=len(compatible)-len(v),bias=sum(v)/len(v),
                    rms=sqrt(sum(x*x for x in v)/len(v))) for k,v in errors.items() if v}
    for k,m in metrics.items():
        a,b = m["predicted"],m["observed"]
        m.update(delta=a-b,absolute=abs(a-b),percent=100*abs(a-b)/abs(b) if b else None)
    for k,name in (("dynamic_pressure_time","pico de q"),("speed_time","pico de velocidade"),("apogee_time","apogeu")):
        if k in metrics:
            events.append(dict(name="B · "+name,time=metrics[k]["observed"]))
    events.sort(key=lambda x:x["time"])
    return dict(metrics=metrics,stats=stats,exclusions=dict(rejected),before=index,
                events=events,boundary=limit if limit<=end else boundary,compatible=len(compatible),residuals=diffs,
                history=history,session=first["session"],defaults=DEFAULTS,start=start,end=end)
