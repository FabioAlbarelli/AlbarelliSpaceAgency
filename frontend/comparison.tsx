import { useState } from "react";
import { metrics, Row } from "./model";
import { Plot } from "./instruments";

export type Match = {
  start: number;
  end: number;
  history: Row[];
  residuals: Row[];
  boundary: number | null;
  session: string;
  compatible: number;
  before: number;
  events: { time: number; name: string }[];
  defaults: Record<string, number>;
  exclusions: Record<string, number>;
  metrics: Record<
    string,
    {
      predicted: number;
      observed: number;
      delta: number;
      absolute: number;
      percent: number | null;
    }
  >;
  stats: Record<
    string,
    { bias: number; rms: number; n: number; excluded: number }
  >;
};
const labels: Record<string, string> = {
  burn: "Queima · s",
  coverage: "Cobertura a 5 Hz · %",
  apogee_time: "Tempo ao apogeu · s",
  speed_time: "Tempo a Vmáx · s",
  dynamic_pressure_time: "Tempo a Max Q · s",
  distance: "Alcance · m",
  mean_altitude: "Apogeu · m",
};
const label = (k: string) => labels[k] ?? metrics[k]?.join(" · ") ?? k;
const fmt = (n: number | null) =>
  n == null ? "—" : n.toLocaleString("pt-BR", { maximumFractionDigits: 3 });
export function Analysis({ m }: { m: Match }) {
  const [limits, set] = useState(m.defaults),
    [expanded, toggle] = useState(false);
  return (
    <section className="intel match">
      <h3>
        Comparação por MET · {fmt(m.start)} a {fmt(m.end)} s
      </h3>
      <p>
        CSV {m.session} · {m.compatible} pares possíveis · {m.before} anteriores
        ao voo
      </p>
      {Object.entries(m.exclusions).map(([reason, n]) => (
        <small key={reason}>
          {reason} · {n}{" "}
        </small>
      ))}
      {m.boundary != null && (
        <p className="warn">
          Não comparável a partir de {fmt(m.boundary)} s · configuração ou fase
          alterada
        </p>
      )}
      <p>
        Máximos no trecho compatível. Δ = A − B. Erro relativo a B. Cobertura
        usa a meta de 100%. Pontos cinza indicam massa antiga excluída.
      </p>
      <div className="scrollmatch">
        <table>
          <thead>
            <tr>
              {[
                "Indicador",
                "A · modelo",
                "B · CSV",
                "Δ",
                "|Δ|",
                "Erro %",
                "Limite",
                "Avaliação",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(m.metrics).map(([k, v]) => {
              const seconds = k === "burn" || k === "apogee_time",
                coverage = k === "coverage";
              const error = seconds ? v.absolute : v.percent;
              return (
                <tr key={k}>
                  <td>{label(k)}</td>
                  {[
                    v.predicted,
                    v.observed,
                    v.delta,
                    v.absolute,
                    v.percent,
                  ].map((n, i) => (
                    <td key={i}>{fmt(n)}</td>
                  ))}
                  <td>
                    {k in limits && (
                      <>
                        <input
                          aria-label={"Limite " + k}
                          type="number"
                          min={0}
                          step="any"
                          value={limits[k]}
                          onChange={(e) =>
                            set({
                              ...limits,
                              [k]: Math.max(0, +e.target.value),
                            })
                          }
                        />
                        {seconds ? " s" : coverage ? " ≥ %" : " %"}
                      </>
                    )}
                  </td>
                  <td>
                    {!(k in limits) || (!coverage && error == null) ? (
                      "—"
                    ) : (
                        coverage ? v.observed >= limits[k] : error! <= limits[k]
                      ) ? (
                      <span className="cyan">Dentro</span>
                    ) : (
                      <span className="warn">Fora</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <details>
        <summary>Eventos e descontinuidades · MET</summary>
        {m.events.map((e, i) => (
          <p key={i}>
            {fmt(e.time)} s · {e.name}
          </p>
        ))}
      </details>
      <details onToggle={(e) => toggle(e.currentTarget.open)}>
        <summary>Resíduos · viés e RMSE</summary>
        <div className="charts">
          {expanded &&
            Object.entries(m.stats).map(([k, v]) => (
              <div key={k}>
                <p>
                  {label(k)} · {v.n} válidos · {v.excluded} excluídos · viés{" "}
                  {fmt(v.bias)} · RMSE {fmt(v.rms)}
                </p>
                <Plot groups={[m.residuals]} k={k} residual />
              </div>
            ))}
        </div>
      </details>
    </section>
  );
}
