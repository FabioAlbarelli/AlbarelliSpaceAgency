import { useEffect, useRef, useState } from "react";
import type { Row } from "./model";
import "./safety.css";

type Device = {
  id: string; name?: string; role?: string; stage?: number; state?: string;
  safe?: string; atm?: number; agl?: number; pressure_ok?: boolean; below_full?: boolean;
};
export type Report = {
  level: string; state: string; devices: Device[];
  alerts: { cause: string; evidence: string; quality: string; level: string; action: string }[];
  estimate: Partial<Record<"impact"|"ballistic"|"margin"|"distance"|"landing", number>>;
  info: {retro?: number; thermal?: { name?: string; temperature?: number; skin?: number };
    equipment?: {name:string; stage:number; module:string}[]};
  checks: Record<string, boolean | null>;
  separated?: boolean;
  approved?: boolean;
  energy?: {level:string; percent?:number; seconds?:number};
};

const manual = ["Nome e descrição conferidos", "Propelentes e estágios conferidos", "Plano de trajetória", "Plano de recuperação"];
const fmt = (x: unknown, unit: string) => x == null || x === "" || !Number.isFinite(Number(x))
  ? "N/D" : Number(x).toLocaleString("pt-BR", { maximumFractionDigits: 2 }) + " " + unit;
const yes = (v?: boolean|null) => v == null ? "N/D" : v ? "sim" : "não";

function Checklist({ report }: { report: Report }) {
  const [confirmed, set] = useState<string[]>([]);
  const checks = Object.entries(report.checks);
  const go = report.approved || checks.length > 0 && checks.every(([,v]) => v === true)
    && confirmed.length === manual.length && report.level === "NORMAL";
  return <details>
    <summary>Pré-voo · <b className={go ? "green" : "warn"}>{go ? "GO" : "NO GO"}</b> · parecer consultivo</summary>
    {!report.approved && <div className="requirements">
      {checks.map(([label,v]) => <span key={label}>{label} · <b>{v == null ? "UNKNOWN" : v ? "GO" : "NO GO"}</b></span>)}
      {manual.map(label => <label key={label}>
        <input type="checkbox" checked={confirmed.includes(label)}
          onChange={e => set(e.target.checked ? [...confirmed,label] : confirmed.filter(x=>x!==label))} />
        {label} · {confirmed.includes(label) ? "GO" : "UNKNOWN"}
      </label>)}
    </div>}
    <small>{report.approved ? "GO registrado pelo comandante nesta sessão." : "Conferência local. A aprovação para atuação ocorre em Pilotagem."}</small>
  </details>;
}

export function Safety({report,phase,row}: {report?: Report; phase?:string; row:Row}) {
  const [visual, show] = useState(true);
  const [sound, enable] = useState(false);
  const context = useRef<AudioContext | null>(null);
  const last = useRef(new Map<string, number>());
  const level = report?.level ?? "UNKNOWN";
  const first = report?.alerts[0];
  const critical = level === "CRITICAL";
  useEffect(() => () => { void context.current?.close(); }, []);
  useEffect(() => {
    const ctx = context.current;
    if (!sound || !ctx || !(critical || level === "WARNING")) return;
    const key = level + first?.cause;
    const now = performance.now();
    if (now - (last.current.get(key) ?? -Infinity) < 30000) return;
    last.current.set(key, now);
    const tone = ctx.createOscillator(), gain = ctx.createGain();
    tone.frequency.value = critical ? 880 : 550;
    gain.gain.value = .07;
    gain.gain.exponentialRampToValueAtTime(.001, ctx.currentTime + .35);
    tone.connect(gain).connect(ctx.destination);
    tone.start(); tone.stop(ctx.currentTime + .36);
  }, [sound, critical, level, first?.cause]);
  if (!report) return <div className="safety muted">
    Segurança · UNKNOWN · {phase === "history" ? "Histórico sem aconselhamento ao vivo" :
      phase === "paused" ? "Pausa confirmada" : phase === "stale" ? "UT sem avanço" :
      phase === "offline" || phase === "disconnected" ? "Comunicação interrompida" : "Aguardando dados atuais"} · Pré-voo NO GO
  </div>;
  const p = report.estimate, t = report.info.thermal;
  return <section className="safety" data-level={critical || visual ? level : ""}>
    <div className="safeHead">
      <strong>Segurança · {level}</strong>
      <span>{report.state}{report.separated && " · separação inferida"}</span>
      <label><input type="checkbox" checked={visual} onChange={e=>show(e.target.checked)}/> Destaques</label>
      <label><input type="checkbox" checked={sound} onChange={e=>{
        if (e.target.checked) {
          context.current ??= new AudioContext();
          void context.current.resume();
        }
        enable(e.target.checked);
      }}/> Som</label>
    </div>
    {report.energy && <div className={report.energy.level==="NORMAL"?"cyan":"warn"}>
      EC · {fmt(report.energy.percent,"%")} · {report.energy.level==="SCIENCE"?"Suspensão de transmissões recomendada":report.energy.level}
      {" · autonomia est. "}{fmt(report.energy.seconds,"s")}
    </div>}
    <div className="reserve">
      <span>AGL <b>{fmt(row.surface_altitude,"m")}</b></span>
      <span>Vertical <b>{fmt(row.vertical_speed,"m/s")}</b></span>
      <span>Impacto est. {p.impact == null && "(balístico)"} <b>{fmt(p.impact ?? p.ballistic,"s")}</b></span>
      <span>Margem est. <b>{fmt(p.margin,"m")}</b></span>
      <span>Contato vertical est. <b>{fmt(p.landing,"m/s")}</b></span>
    </div>
    {report.devices.map(d=><div key={d.id}>
      #{d.id} {d.name ?? "Paraquedas"} · {d.role ?? "tipo N/D"} · estágio {d.stage ?? "N/D"} · <b>{d.state ?? "N/D"}</b>
      {" · Safe KSP "} {d.safe ?? "N/D"} · mínimo {fmt(d.atm,"atm")} atingido {yes(d.pressure_ok)}
      {" · abertura "} {fmt(d.agl,"m AGL")} · abaixo {yes(d.below_full)}
    </div>)}
    <div role="status">{first ? "Prioridade · " + first.action : "Acompanhamento manual · recuperação sem garantia"}</div>
    {report.alerts.map(a=><div key={a.cause+a.evidence}>{a.level} · {a.cause} · {a.evidence} ({a.quality}) · {a.action}</div>)}
    <details><summary>Modelo e componentes</summary>
      <p>Terreno fixo, sem manobra. Arrasto da configuração atual ou queda balística sem ar. Reserva experimental de {fmt(p.distance,"m")} para reação e frenagem. Safe exige confirmação no KSP.</p>
      <p>Desvio retrógrado {fmt(report.info.retro,"rad")} · amostra térmica {t?.name ?? "N/D"} · interna {fmt(t?.temperature,"K")} · externa {fmt(t?.skin,"K")}</p>
      Potenciais sistemas de proteção e pouso · {report.info.equipment?.map(x=>x.name+" ("+x.module+", estágio "+(x.stage??"N/D")+")").join(", ") || "N/D"}
    </details>
    {row.situation === "pre_launch" && <Checklist report={report}/>}
  </section>;
}
