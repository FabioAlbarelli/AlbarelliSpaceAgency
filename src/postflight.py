"""Análise local de CSVs ASA, sem conexão com o jogo."""
import argparse
import csv
from html import escape
from math import isfinite
from pathlib import Path


def number(row, key):
    try:
        x = float(row.get(key))
        return x if isfinite(x) else None
    except (TypeError, ValueError):
        return None


def events(previous, row):
    result = []
    for key, label in (("current_stage", "estágio"), ("situation", "situação")):
        old, new = previous.get(key), row.get(key)
        if old is not None and new not in (None, "") and new != old:
            result.append(f"{label} {old} → {new}")
    before, mass = number(previous, "mass"), number(row, "mass")
    if (before and mass is not None and row.get("situation") == "pre_launch"
            and number(row, "thrust") == 0 and abs(mass-before) > .05*before):
        result.append("verificar massa em solo")
    for key in ("thrust", "vertical_speed"):
        a, b = number(previous, key), number(row, key)
        if key == "vertical_speed" and b is not None and b > 5:
            previous["_ascending"] = True
        if a is None or b is None:
            continue
        if key == "thrust":
            if a <= 0 < b:
                result.append("ignição")
            if a > 0 >= b:
                result.append("fim de empuxo")
        elif a > 0 >= b and previous.pop("_ascending", False) and row.get("situation") == "flying":
            result.append("ápice estimado")
    previous.update({k: v for k, v in row.items() if v not in (None, "")})
    return result


def flights(paths):
    segments = []
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
        if rows:
            segments.append(rows)
    groups = []
    for rows in sorted(segments, key=lambda s: s[0]["utc"]):
        for r in rows:
            if number(r, "ut") is None:
                raise ValueError("UT inválida")
            if groups:
                p = groups[-1][-1]
                same = all(p.get(k) == r.get(k) for k in ("mission", "body", "vessel", "revision"))
                if (same and float(r["ut"]) > float(p["ut"])
                        and (None in (number(r, "met"), number(p, "met"))
                             or number(r, "met") >= number(p, "met"))
                        and not (p["situation"] == "landed" and r["situation"] == "pre_launch")):
                    groups[-1].append(r)
                    continue
            groups.append([r])
    return groups


METRICS = {"mean_altitude": "Altitude ASL (m)", "speed": "Velocidade (m/s)",
           "vertical_speed": "Vertical (m/s)", "mass": "Massa (kg)",
           "thrust": "Empuxo (N)", "dynamic_pressure": "Pressão dinâmica (Pa)",
           "twr": "TWR", "pitch": "Pitch (°)"}


def chart(rows, key):
    points = [(number(r, "met"), number(r, key), number(r, "ut")) for r in rows]
    valid = [(x, y) for x, y, _ in points if None not in (x, y)]
    if not valid:
        return "<p>Sem dados</p>"
    lo, hi = min(y for x, y in valid), max(y for x, y in valid)
    end = max(x for x, y in valid)
    path, last = [], None
    for x, y, ut in points:
        if x is None or y is None:
            last = None
            continue
        op = "M" if last is None or ut-last > .5 else "L"
        path.append(f"{op}{10+480*x/(end or 1):.2f},{132-120*(y-lo)/(hi-lo or 1):.2f}")
        last = ut
    return (f"<p>Mín. {lo:.2f} · Máx. {hi:.2f} · n={len(valid)} · MET 0–{end:.2f} s</p>"
            f'<svg viewBox="0 0 500 145"><path fill="none" stroke="#007578" stroke-width="2" d="{" ".join(path)}"/></svg>')


def summary(rows, label):
    previous, log = {}, []
    for r in rows:
        for event in events(previous, r):
            log.append(f"<li>UT {float(r['ut']):.2f} · {escape(event)}</li>")
    r = rows[0]
    ids = ", ".join(dict.fromkeys(x["session"][:8] for x in rows))
    title = f"{label} · {r['mission']} · {r['vessel']} · {r.get('revision', '')} · {r['body']}"
    return (f"<section><h2>{escape(title)}</h2>{len(rows)} amostras · {escape(ids)}"
            + "".join(f"<h3>{name}</h3>"+chart(rows, k) for k, name in METRICS.items())
            + "<h3>Transições observadas</h3><ul>"+"".join(log)+"</ul></section>")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--flight", nargs="+", action="append", required=True,
                        metavar="RÓTULO_OU_PADRÃO")
    parser.add_argument("--output", type=Path, default=Path("telemetry/comparacao.html"))
    args = parser.parse_args()
    html = """<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>ASA | Pós-voo</title>
<style>body{font:16px system-ui;color:#153248;background:#eff5f6;margin:2rem}
main{display:flex;gap:1rem}section{background:white;padding:1rem;min-width:390px;flex:1}
svg{width:100%;background:#f5fafa}h3{border-top:1px solid #bad3d3;padding-top:1em}</style>
<h1>ASA · Comparação de voos</h1>Escalas individuais · interrupções acima de 0,50 s UT · pitch legado em referencial do astro<main>"""
    for label, *patterns in args.flight:
        paths = {p for pattern in patterns for p in Path("telemetry").glob(pattern) if p.suffix == ".csv"}
        groups = flights(paths)
        if not groups:
            parser.error(f"Sem amostras para {label}")
        html += "".join(summary(g, label) for g in groups)
    if args.output.suffix.lower() != ".html":
        parser.error("Use saída .html")
    with args.output.open("x", encoding="utf-8") as out:
        out.write(html+"</main></html>")
    print(args.output)
