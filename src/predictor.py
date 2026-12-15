"""Deterministic planner-facing offline API. No simulator, file or web access."""
from dataclasses import replace
from math import radians, hypot, isfinite
from .dynamics import advance, evaluate, initial, orbital, power_at, validate

VERSION = "0.3.2.1"
PEAKS = {"mean_altitude":"Máxima ASL", "speed":"Velocidade máxima",
         "acceleration":"Aceleração máxima", "dynamic_pressure":"Pressão dinâmica máxima"}


def window_fraction(a,b,limits=(("mean_altitude",57000,63000),("speed",210,400))):
    """Intersection of the two admissible intervals on a linear sample segment."""
    lo,hi = 0.,1.
    for key,left,right in limits:
        x,y = a[key],b[key]
        if x == y:
            if not left <= x <= right:
                return None
        else:
            u,v = sorted(((left-x)/(y-x),(right-x)/(y-x)))
            lo,hi = max(lo,u),min(hi,v)
    return lo if lo <= hi else None


def propagate(w,c,s,trace=True):
    validate(w,c,s)
    state = initial(w,c,s)
    start_orbit = orbital(w,state)
    t = burn = 0.
    fuel = c.fuel
    events,rows,peaks = [],[],{}
    prev = apex = window = None
    separated = False

    def event(label,when):
        events.append(dict(name=label,time=when))

    for _ in range(30012):
        if t >= s.separation and not separated:
            if s.mode != "orbit" and fuel and t < s.cutoff:
                raise ValueError("Separação requer corte ou esgotamento anterior")
            state = (*state[:6],state[6]-s.discard,state[7])
            separated = True
            event("Separação prescrita",t)
        power = power_at(c,s,t,fuel)
        row = evaluate(w,c,s,t,state,power,True)
        row["fuel"] = fuel
        if not all(isfinite(x) for x in state) or abs(row["speed"]) > 1e8:
            raise ValueError("Integração instável. Reduza o passo.")
        if prev:
            if prev["throttle"] != power and prev["throttle"]:
                # Include the one-sided peak immediately before a power change.
                left = evaluate(w,c,s,t,state,prev["throttle"],True)
                if not (separated and t == s.separation) and left["acceleration"] > peaks["acceleration"][0]:
                    peaks["acceleration"] = (left["acceleration"],t)
            if prev["thrust"] and not power:
                event("Esgotamento" if not fuel else "Corte prescrito", t)
            if w.top and (prev["mean_altitude"] < w.top) != (row["mean_altitude"] < w.top):
                f = (w.top-prev["mean_altitude"])/(row["mean_altitude"]-prev["mean_altitude"])
                event("Entrada atmosférica" if row["mean_altitude"] < w.top else "Saída atmosférica",
                      prev["met"]+f*(t-prev["met"]))
            if prev["vertical_speed"] > 0 >= row["vertical_speed"] and prev["vertical_speed"] > 1e-7:
                f = prev["vertical_speed"]/(prev["vertical_speed"]-row["vertical_speed"])
                at = prev["met"]+f*(t-prev["met"])
                if apex is None or prev["mean_altitude"] > apex[0]:
                    apex = (prev["mean_altitude"],at)
                event("Apogeu",at)
            if window is None:
                f = window_fraction(prev,row)
                if f is not None:
                    window = prev["met"]+f*(t-prev["met"])
        if power and (not prev or not prev["thrust"]):
            event("Início da propulsão",t)
        for key in PEAKS:
            if key not in peaks or row[key] > peaks[key][0]:
                peaks[key] = (row[key],t)
        if trace:
            rows.append(row)
        if t and row["mean_altitude"] <= 1e-6 and row["vertical_speed"] <= 0:
            event("Interseção com a esfera ASL",t)
            break
        if t >= s.duration-1e-9:
            break
        if not t and s.height == 0 and s.mode != "orbit" and row["twr"] <= 1:
            raise ValueError("Empuxo inicial insuficiente para decolagem")
        h = min([s.step]+[x-t for x in (s.cutoff,s.switch,s.separation,s.duration) if x > t])
        rate = row["flow"]
        if rate:
            h = min(h,fuel/rate)
        end = advance(w,c,s,t,state,power,h)
        if hypot(*end[:3]) < w.radius:
            low,high = 0.,h
            for _ in range(32):
                mid = (low+high)/2
                test = advance(w,c,s,t,state,power,mid)
                if hypot(*test[:3]) > w.radius:
                    low = mid
                else:
                    high = mid
            h = high
            end = advance(w,c,s,t,state,power,h)
        if rate:
            burn += h
            fuel = max(0.,fuel-rate*h)
            if fuel < 1e-8:
                fuel = 0.
        t += h
        state,prev = end,row
    else:
        raise ValueError("Orçamento de integração excedido")
    for key,label in PEAKS.items():
        if key != "dynamic_pressure" or peaks[key][0] > 0:
            event(label,peaks[key][1])
    summary = {k:v[0] for k,v in peaks.items()}
    hit = any(e["name"].startswith("Interseção") for e in events)
    summary.update(consumed=c.fuel-fuel,burn=burn,apogee_time=apex[1] if apex else None,
                   distance=row["distance"],elapsed=t,loss=row["loss"])
    return dict(summary=summary,events=sorted(events,key=lambda x:x["time"]),rows=rows,
                arrival=[row["latitude"],row["longitude"]] if hit else None,
                initial_orbit=start_orbit,orbit=orbital(w,state),
                window=dict(time=window,body=w.name=="Kerbin",component=c.swivel,
                            match=window is not None and w.name=="Kerbin" and c.swivel))


def predict(w,c,s):
    """Nominal half-step, coarse convergence check and one-factor sensitivity."""
    coarse = propagate(w,c,s,False)["summary"]
    result = propagate(w,c,replace(s,step=s.step/2))
    nominal = result["summary"]
    error = {k:abs(v-coarse[k]) for k,v in nominal.items() if v is not None and coarse[k] is not None}
    cases = {}
    for sign in (-1,1):
        def scale(pct):
            return 1+sign*pct/100
        trials = {
            "Cd 25%":(c,replace(s,cd=s.cd*scale(25))),
            "Massa 1%":(replace(c,mass=c.mass*scale(1)),s),
            "Densidade 10%":(c,replace(s,density=s.density*scale(10))),
        }
        if s.mode != "orbit":
            trials.update({"Empuxo 3%":(replace(c,thrust=c.thrust*scale(3)),s),
                           "Isp 3%":(replace(c,isp=c.isp*scale(3),vacuum=c.vacuum*scale(3)),s),
                           "Inclinação 2°":(c,replace(s,bias=s.bias+sign*radians(2)))})
        for name,(craft,scenario) in trials.items():
            try:
                value = propagate(w,craft,scenario,False)["summary"]
            except ValueError as exc:
                value = {"error":str(exc)}
            cases[("−" if sign<0 else "+")+name] = value
    bounds = {}
    for key,value in nominal.items():
        values = [x[key] for x in [nominal,*cases.values()] if x.get(key) is not None]
        bounds[key] = [min(values),max(values)] if values else [None,None]
    issues = []
    if w.top and len(w.profile) < 10:
        issues.append("Perfil atmosférico esparso")
    if any("error" in x for x in cases.values()):
        issues.append("Perturbações inviáveis excluídas da faixa")
    if any(error.get(k,0)>max(1,abs(nominal[k])*.01) for k in PEAKS):
        issues.append("Diferença numérica relevante. Diminua o passo.")
    if nominal["apogee_time"] is None:
        issues.append("Apogeu não resolvido no intervalo")
    result.update(bounds=bounds,sensitivity=cases,error=error,quality=issues)
    return result
