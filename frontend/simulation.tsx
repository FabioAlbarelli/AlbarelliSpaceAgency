import { useState, useEffect } from "react";
import { ChartSpline } from "lucide-react";
import { api, Entry, Row, fmt } from "./model";
import { Plot } from "./instruments";
import "./simulation.css";
import { Analysis, Match } from "./comparison";

type Series = Record<string, number | null>;
type Index = {
  profiles: {
    id: string;
    utc: string;
    context: Record<string, string>;
    bodies: string[];
  }[];
  runs: {
    id: string;
    version: string;
    created: string;
    mode: string;
    body: string;
    vessel: string;
  }[];
};
type Run = {
  id: string;
  created: string;
  version: string;
  inputs: {
    request: Record<string, number | string>;
    origin: Record<string, string>;
    assumptions: string[];
    configuration: unknown;
  };
  result: {
    summary: Series;
    bounds: Record<string, (number | null)[]>;
    rows: Row[];
    error: Series;
    quality: string[];
    sensitivity: Record<string, Series>;
    events: { name: string; time: number }[];
    orbit: Series;
    initial_orbit: Series;
    arrival: number[] | null;
    window: {
      match: boolean;
      body: boolean;
      component: boolean;
      time: number | null;
    };
  };
};
const units: Record<string, string[]> = {
  mean_altitude: ["Máxima ASL", "m"],
  speed: ["Velocidade máxima", "m/s"],
  acceleration: ["Aceleração máxima", "m/s²"],
  dynamic_pressure: ["Pressão dinâmica máxima", "Pa"],
  consumed: ["Consumo", "kg"],
  burn: ["Propulsão", "s"],
  apogee_time: ["Tempo ao apogeu", "s"],
  distance: ["Alcance final", "m"],
  elapsed: ["Tempo integrado", "s"],
  loss: ["Perda por arrasto", "m/s"],
};
const modes: Record<string, string> = {
  vertical: "Vertical",
  inclined: "Inclinado",
  orbit: "Orbital sem propulsão",
};
function num(v: unknown) {
  return typeof v === "number"
    ? v.toLocaleString("pt-BR", {
        maximumSignificantDigits: 4,
        notation:
          Math.abs(v) >= 1e7 || (v !== 0 && Math.abs(v) < 0.001)
            ? "scientific"
            : "standard",
      })
    : "N/D";
}
function input(
  key: string,
  title: string,
  value: number | string,
  min?: number,
  max?: number,
) {
  return (
    <label key={key}>
      {title}
      <input
        name={key}
        type="number"
        step="any"
        defaultValue={value}
        min={min}
        max={max}
        required={value !== ""}
      />
    </label>
  );
}
function Results({
  run,
  other,
  hist,
}: {
  run: Run;
  other: Run | null;
  hist: string | null;
}) {
  const r = run.result,
    o = r.orbit;
  const [m, show] = useState<Match | null>(null),
    [query, apply] = useState(""),
    [problem, warn] = useState("");
  useEffect(() => {
    if (!hist) return;
    let active = true;
    show(null);
    warn("");
    api<Match>("forecasts/" + run.id + "/compare/" + hist + "?" + query)
      .then((x) => {
        if (active) show(x);
      })
      .catch((e) => {
        if (active) warn(e.message);
      });
    return () => {
      active = false;
    };
  }, [hist, run.id, query]);
  const overlay = other?.result.rows ?? m?.history;
  const nominal = m
    ? r.rows.filter((x) => Number(x.met) >= m.start && Number(x.met) <= m.end)
    : r.rows;
  const groups = overlay ? [nominal, overlay] : [nominal];
  return (
    <>
      <section className="intel">
        <h3>
          Previsão nominal · {String(run.inputs.request.body)} ·{" "}
          {run.inputs.origin.vessel}
        </h3>
        <p className="cyan">
          {run.created} · {run.id} · motor {run.version}
        </p>
        <p className="warn">
          Estimativa exploratória · extremos de variações individuais, sem
          probabilidade associada. O máximo no intervalo pode não ser o apogeu.
        </p>
        <div className="intel-grid">
          {Object.entries(units).map(([k, [label, unit]]) => (
            <div key={k}>
              <small>{label}</small>
              <b>
                {num(r.summary[k])} {unit}
              </b>
              <small>Faixa {r.bounds[k].map(num).join(" — ")}</small>
              {other && (
                <small className="warn">
                  B · {num(other.result.summary[k])} {unit}
                </small>
              )}
            </div>
          ))}
        </div>
        <p>
          Janela Swivel ·{" "}
          {r.window.time == null ? "sem cruzamento" : num(r.window.time) + " s"}{" "}
          · {r.window.body ? "Kerbin" : "outro corpo"} ·{" "}
          {r.window.component
            ? "componente identificado"
            : "peça não confirmada"}{" "}
          ·{" "}
          {r.window.match
            ? "coincidência matemática"
            : "critérios não atendidos"}
          . Somente o jogo confirma o contrato.
        </p>
        <p>
          {r.arrival
            ? "Interseção ASL · latitude e longitude " +
              r.arrival.map((x) => num((x * 180) / Math.PI) + "°").join(" / ")
            : "Sem interseção ASL no período."}{" "}
          Sem previsão de terreno ou sobrevivência.
        </p>
        <details open>
          <summary>Hipóteses e qualidade</summary>
          <p>
            Janela avaliada em Kerbin · 57.000–63.000 m ASL e 210–400 m/s de
            superfície com LV-T45 Swivel. Nenhuma ação no jogo.
          </p>
          {r.quality.map((x) => (
            <p key={x} className="warn">
              {x}
            </p>
          ))}
          {run.inputs.assumptions
            .filter((a) => !r.quality.some((q) => a.startsWith(q)))
            .map((x, i) => (
              <p key={i}>{x}</p>
            ))}
          <p>
            Diferença ao reduzir o passo pela metade · máxima ASL{" "}
            {num(r.error.mean_altitude)} m · velocidade máxima{" "}
            {num(r.error.speed)} m/s · pressão dinâmica máxima{" "}
            {num(r.error.dynamic_pressure)} Pa.
          </p>
        </details>
        <details>
          <summary>Órbita osculante · estado final</summary>
          <p>
            Apoastro {num(o.apoapsis)} m · periastro {num(o.periapsis)} m ·
            inclinação{" "}
            {o.inclination == null
              ? "N/D"
              : num((o.inclination * 180) / Math.PI) + "°"}{" "}
            · excentricidade {num(o.eccentricity)} · energia {num(o.energy)}{" "}
            J/kg.
          </p>
          <p>
            Interseção geométrica da cônica com atmosfera ·{" "}
            {o.atmospheric ? "sim" : "não"} · esfera ASL ·{" "}
            {o.intersects ? "sim" : "não"}. Consulte a sequência de eventos para
            a trajetória integrada.
          </p>
        </details>
        <details>
          <summary>Eventos calculados</summary>
          {r.events.map((x, i) => (
            <p key={i}>
              {fmt(x.time)} s · {x.name}
            </p>
          ))}
        </details>
        <details>
          <summary>Sensibilidade · máximos ASL e velocidade</summary>
          {Object.entries(r.sensitivity).map(([k, v]) => (
            <p key={k}>
              {k} ·{" "}
              {v.error
                ? String(v.error)
                : num(v.mean_altitude) + " m · " + num(v.speed) + " m/s"}
            </p>
          ))}
        </details>
        <details>
          <summary>Configuração congelada e origem</summary>
          <pre>{JSON.stringify(run.inputs, null, 2)}</pre>
        </details>
      </section>
      <p>
        <span className="cyan">
          A · previsão v{run.version} ·{" "}
          {String(run.inputs.request.interpolation ?? "log")} ·{" "}
          {String(run.inputs.request.calibration ?? "inspection")}
        </span>{" "}
        {overlay && (
          <span className="warn">
            {" "}
            / B ·{" "}
            {other
              ? "previsão salva v" + other.version + " · " + other.id
              : "voo histórico"}{" "}
          </span>
        )}
        · tempo desde início em segundos, histórico por MET
      </p>
      {hist && (
        <form
          className="params"
          onSubmit={(e) => {
            e.preventDefault();
            const q = new URLSearchParams();
            new FormData(e.currentTarget).forEach((v, k) => {
              if (v) q.set(k, String(v));
            });
            apply(q.toString());
          }}
        >
          <label>
            MET inicial (s)
            <input
              type="number"
              name="start"
              step="any"
              min="0"
              defaultValue="0"
            />
          </label>
          <label>
            MET final (s)
            <input
              type="number"
              name="end"
              step="any"
              min="0"
              placeholder="Fim da previsão"
            />
          </label>
          <button>Aplicar intervalo</button>
        </form>
      )}
      {problem && <p className="warn">{problem}</p>}
      {hist && !m && !problem && <p>Consultando histórico…</p>}
      {m && (
        <>
          <Analysis m={m} />
          {!m.history.some((x) => x.distance != null) && (
            <p className="warn">
              Alcance histórico indisponível · coordenadas insuficientes
            </p>
          )}
        </>
      )}
      <div className="charts">
        {[
          "mean_altitude",
          "speed",
          "vertical_speed",
          "mass",
          "thrust",
          "twr",
          "dynamic_pressure",
        ].map((k) => (
          <Plot
            key={k}
            groups={groups}
            markers={m?.events}
            boundary={m?.boundary}
            k={k}
            simulated={other ? 2 : 1}
          />
        ))}
        <Plot
          horizontal
          groups={groups}
          simulated={other ? 2 : 1}
          k="mean_altitude"
        />
      </div>
    </>
  );
}
export function Simulation({ flights }: { flights: Entry[] }) {
  const [index, set] = useState<Index>({ profiles: [], runs: [] }),
    [id, pick] = useState(""),
    [mode, choose] = useState("vertical");
  const [run, select] = useState<Run | null>(null),
    [other, compare] = useState<Run | null>(null),
    [hist, history] = useState<string | null>(null);
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const profile = index.profiles.find((p) => p.id === id) ?? index.profiles[0];
  async function refresh() {
    set(await api<Index>("forecasts"));
  }
  useEffect(() => {
    refresh().catch(() => fail("Não foi possível ler as inspeções locais."));
  }, []);
  const options = index.runs.map((x) => (
    <option key={x.id} value={x.id}>
      {x.created.slice(0, 19)} UTC · {x.vessel} · {x.body} · {modes[x.mode]} · v
      {x.version}
    </option>
  ));
  return (
    <div className="sim">
      <section className="intel">
        <h3>
          <ChartSpline />
          Simulação offline · sem atuação
        </h3>
        <p className="warn">Perfis históricos · a seleção é independente da nave ativa.</p>
        {!profile ? (
          <p>
            Sem perfil registrado. Faça uma inspeção em Engenharia antes de
            simular.
          </p>
        ) : (
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              const args: Record<string, string | number> = {
                profile: profile.id,
                mode,
              };
              for (const [k, v] of new FormData(e.currentTarget).entries())
                if (v !== "")
                  args[k] = ["body", "interpolation", "calibration"].includes(k)
                    ? String(v)
                    : Number(v);
              wait(true);
              fail("");
              try {
                const data = await api<Run>("forecasts", args);
                select(data);
                await refresh();
              } catch (e) {
                fail(e instanceof Error ? e.message : "Falha no cálculo");
              } finally {
                wait(false);
              }
            }}
          >
            <label className="long">
              Perfil registrado
              <select value={profile.id} onChange={(e) => pick(e.target.value)}>
                {index.profiles.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.context.vessel} · {p.context.revision} ·{" "}
                    {p.context.mission} · {p.utc}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Corpo de simulação
              <select
                key={profile.id}
                name="body"
                defaultValue={profile.context.body}
              >
                {profile.bodies.map((b) => (
                  <option key={b}>{b}</option>
                ))}
              </select>
            </label>
            <label>
              Interpolação
              <select name="interpolation">
                <option value="log">Logarítmica</option>
                <option value="linear">Linear</option>
                <option value="monotone">Monotônica</option>
              </select>
            </label>
            <label>
              Atmosfera
              <select name="calibration">
                <option value="inspection">Inspeção selecionada</option>
                <option value="asa003">
                  Experimental · ASA-003 + Kerbin (5 níveis)
                </option>
              </select>
            </label>
            <label>
              {" "}
              Cenário
              <select value={mode} onChange={(e) => choose(e.target.value)}>
                {Object.entries(modes).map(([k, v]) => (
                  <option key={k} value={k}>
                    {v}
                  </option>
                ))}
              </select>
            </label>
            <div className="params" key={mode}>
              {input(
                "height",
                "Altitude ASL (m)",
                mode === "orbit" ? 100000 : 70,
                0,
              )}
              {input("latitude", "Latitude (°)", 0, -90, 90)}
              {input("longitude", "Longitude (°)", 0, -180, 180)}
              {input("heading", "Rumo do norte (°)", 90, 0, 360)}
              {mode === "orbit" && (
                <label>
                  <input
                    type="checkbox"
                    style={{ width: "auto" }}
                    name="circular"
                    value="1"
                  />{" "}
                  Usar velocidade circular em vez da horizontal
                </label>
              )}
              {mode !== "vertical" &&
                input(
                  "speed",
                  mode === "orbit"
                    ? "Horizontal inercial (m/s)"
                    : "Horizontal relativa (m/s)",
                  0,
                  0,
                )}
              {mode !== "vertical" &&
                input("vertical", "Velocidade radial (m/s)", 0)}
              {mode === "inclined" && (
                <>
                  {input("tilt", "Desvio da vertical (°)", 30, 0, 90)}
                  {input("turn", "Rampa de atitude (s)", 12, 0)}
                </>
              )}
              {input(
                "duration",
                "Horizonte (s)",
                mode === "orbit" ? 3600 : 180,
                1,
                86400,
              )}
              {input(
                "step",
                "Passo base (s)",
                mode === "orbit" ? 4 : 0.5,
                0.02,
                mode === "orbit" ? 30 : 1,
              )}
              {input("area", "Área (m²)", 1, 0.001)}
              {input("cd", "Coeficiente Cd", 0.4, 0)}
              {input("gamma", "γ opcional · Mach", "", 1, 2)}
              {mode !== "orbit" && (
                <>
                  {input("accessible", "Fração acessível (0–1)", 1, 0, 1)}
                  {input("power", "Potência inicial (0–1)", 1, 0, 1)}
                  {input("switch", "Troca de potência (s)", "", 0.001)}
                  {input("second", "Segunda potência (0–1)", 1, 0, 1)}
                  {input("cutoff", "Corte opcional (s)", "", 0.001)}
                </>
              )}
            </div>
            <details>
              <summary>Separação opcional · somente descarte inerte</summary>
              <div className="params">
                {input("separation", "Instante (s)", "", 0.001)}
                {input("discard", "Massa descartada (kg)", 0, 0)}
                {input("next_area", "Área após evento (m²)", 1, 0.001)}
              </div>
            </details>
            <button disabled={busy} className="primary">
              {busy ? "Calculando…" : "Calcular e salvar"}
            </button>
          </form>
        )}
        <div className="params">
          <label>
            Previsão A
            <select
              aria-label="Previsão A"
              value={run?.id ?? ""}
              onChange={async (e) => {
                try {
                  select(
                    e.target.value
                      ? await api<Run>("forecasts/" + e.target.value)
                      : null,
                  );
                } catch {
                  fail("Previsão indisponível");
                }
              }}
            >
              <option value="">Selecionar</option>
              {options}
            </select>
          </label>
          <label>
            Comparar com B
            <select
              aria-label="Comparar com B"
              onChange={async (e) => {
                const key = e.target.value;
                compare(null);
                history(null);
                try {
                  if (key.startsWith("csv:")) history(key.slice(4));
                  else if (key) compare(await api<Run>("forecasts/" + key));
                } catch {
                  fail("Comparação indisponível");
                }
              }}
            >
              <option value="">Sem comparação</option>
              <optgroup label="Previsões">{options}</optgroup>
              <optgroup label="Histórico">
                {flights.map((f) => (
                  <option key={f.id} value={"csv:" + f.id}>
                    {f.name}
                  </option>
                ))}
              </optgroup>
            </select>
          </label>
        </div>
        {error && (
          <p role="alert" className="warn">
            {error} {run ? "O resultado abaixo é o registro anterior." : ""}
          </p>
        )}
      </section>
      {run && (
        <Results key={run.id + hist} run={run} other={other} hist={hist} />
      )}
    </div>
  );
}
