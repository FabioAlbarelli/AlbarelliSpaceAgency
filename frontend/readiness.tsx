import { useEffect, useState } from "react";
import { Orbit } from "lucide-react";
import { api } from "./model";

type Budget = {
  stages: { motor: string; stage: number; start: number; end: number;
    discard: number; duration: number; dv: number; fuel: number }[];
  vacuum: number; sea: number; twr: number; speed: number; braking: number;
  reserve: number; fuel: number; ascent: number; periapsis: number;
};

const fmt = (n: number) => n.toLocaleString("pt-BR", { maximumFractionDigits: 2 });

export function Readiness() {
  const [query, change] = useState("periapsis=30000&buffer=0");
  const [plan, set] = useState<Budget>();
  const [error, fail] = useState("");
  useEffect(() => {
    let cancelled = false;
    set(undefined);
    fail("");
    api<Budget>("readiness/asa-011?" + query)
      .then(value => { if (!cancelled) set(value); })
      .catch(e => { if (!cancelled) fail(e.message); });
    return () => { cancelled = true; };
  }, [query]);
  return <section className="intel">
    <h3><Orbit /> ASA-011 · Explorer III Rev. 01</h3>
    <p className="warn">NO GO · estudo offline do projeto · sem vínculo com a nave ativa</p>
    <p>Kerbin · 100 km ASL · circular equatorial para leste. Massas do projeto e desempenho nominal stock.</p>
    {plan && <>
      <div className="intel-grid">
        {plan.stages.map(b => <div key={b.stage}>
          <small>Estágio {b.stage} · {b.motor}</small>
          <b className="cyan">{fmt(b.dv)} m/s no vácuo</b>
          {fmt(b.start)} → {fmt(b.end)} kg
          <small>{fmt(b.fuel)} kg consumidos em {fmt(b.duration)} s ideais</small>
          <small>Descarte modelado · {fmt(b.discard)} kg</small>
        </div>)}
        <div><small>Δv ideal total</small><b>{fmt(plan.vacuum)} m/s no vácuo</b>
          {fmt(plan.sea)} m/s a 1 atm constante
          <small>TWR inicial a 1 atm · {fmt(plan.twr)}</small></div>
        <div><small>Velocidade circular inercial</small><b>{fmt(plan.speed)} m/s</b>
          <small>O custo de inserção depende da trajetória.</small></div>
      </div>
    </>}
    <form onSubmit={event => {
      event.preventDefault();
      const data = new FormData(event.currentTarget);
      change(new URLSearchParams({ periapsis: String(Number(data.get("km")) * 1000),
        buffer: String(data.get("buffer")) }).toString());
    }}>
      <label>Periastro hipotético (km ASL)
        <input name="km" type="number" min="0" max="69.99" step="0.01" defaultValue="30" required />
      </label>
      <label>Reserva adicional (m/s)
        <input name="buffer" type="number" min="0" max="2000" step="any" defaultValue="0" required />
      </label>
      <button className="primary">Recalcular orçamento</button>
    </form>
    <div role="status">{error || (plan ?
      <p>Periastro de {fmt(plan.periapsis/1000)} km · frenagem impulsiva de {fmt(plan.braking)} m/s.
        Reserva total de <b>{fmt(plan.reserve)} m/s</b> ({fmt(plan.fuel)} kg no Swivel).
        Restam {fmt(plan.ascent)} m/s ideais no vácuo para subida e circularização.</p>
      : "Calculando…")}</div>
    <small>Sem perdas de gravidade ou arrasto, curva gravitacional, reacendimento validado ou simulação térmica.
      O periastro é uma hipótese de cálculo. A recuperação orbital permanece sem aprovação.</small>
  </section>;
}
