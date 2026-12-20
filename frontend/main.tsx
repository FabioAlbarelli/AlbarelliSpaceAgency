import { Safety } from "./safety";
import { useEffect, useState, useRef } from "react";
import { createRoot } from "react-dom/client";
import Markdown from "react-markdown";
import gfm from "remark-gfm";
import {
  Radio,
  Rocket,
  Orbit,
  ChartSpline,
  ScrollText,
  Play,
  Pause,
  RefreshCw,
  FileText,
  Square,
  CircleDot,
  ChevronRight,
  Satellite,
  Joystick,
  Database,
} from "lucide-react";
import {
  Row,
  Flight,
  Live,
  Catalog,
  api,
  reading,
  empty,
  plots,
  Entry,
} from "./model";
import { FlightBoard, Plot, Events } from "./instruments";
import "./style.css";
import { Simulation } from "./simulation";
import { Readiness } from "./readiness";
import { Intelligence } from "./intelligence";
import { Pilot } from "./pilot";
import { Conditions } from "./conditions";
import { Operations, Notes, csvLabel } from "./operations";

const tabs = ["Voo", "Missões", "Engenharia", "Contratos", "Pilotagem"];
const icons = [Rocket, Orbit, ChartSpline, ScrollText, Joystick];
const blank: Catalog = { flights: [], docs: [], missions: [], errors: [] };
function Options({ items }: { items: Entry[] }) {
  return items.map((item) => (
    <option key={item.id} value={item.id}>
      {item.name}
    </option>
  ));
}
function useLink() {
  const [live, set] = useState<Live>({
    seq: 0,
    row: null,
    status: "Em espera",
    events: [],
    running: false,
    recording: false,
  });
  const [online, link] = useState(false);
  const [samples, append] = useState<Row[]>([]);
  useEffect(() => {
    let done = false,
      ws: WebSocket,
      timeout: number,
      last = "",
      heartbeat = 0;
    function connect() {
      heartbeat = performance.now();
      ws = new WebSocket("ws://" + location.host + "/api/live");
      ws.onmessage = (e) => {
        const next: Live = JSON.parse(e.data);
        heartbeat = performance.now();
        link(true);
        set((old) =>
          old.seq === next.seq &&
          old.running === next.running &&
          old.recording === next.recording &&
          old.phase === next.phase &&
          Math.floor(old.age ?? -1) === Math.floor(next.age ?? -1) &&
          old.status === next.status
            ? old
            : next,
        );
        const r = next.row;
        if (r && last !== r.session + "-" + r.ut) {
          last = r.session + "-" + r.ut;
          append((a) =>
            a.at(-1)?.session === r.session ? [...a.slice(-299), r] : [r],
          );
        }
        if (!r && last) {
          last = "";
          append([]);
        }
      };
      ws.onclose = () => {
        link(false);
        if (!done) timeout = window.setTimeout(connect, 1200);
      };
    }
    connect();
    const watchdog = setInterval(() => {
      if (heartbeat && performance.now() - heartbeat > 3000) {
        link(false);
        ws.close();
        heartbeat = 0;
      }
    }, 500);
    return () => {
      clearInterval(watchdog);
      done = true;
      clearTimeout(timeout);
      ws.close();
    };
  }, []);
  return { online, live, samples };
}

function App() {
  const [engineering, section] = useState(0);
  const [tab, go] = useState(0),
    [lib, list] = useState(blank),
    [error, alert] = useState("");
  const [mission, select] = useState(""),
    [revision, rev] = useState("01");
  const [vehicle, name] = useState(""),
    [description, describe] = useState("");
  const [doc, open] = useState(""),
    [md, write] = useState("");
  const [a, A] = useState(""),
    [b, B] = useState(""),
    [left, L] = useState(empty),
    [right, R] = useState(empty);
  const [replay, load] = useState(empty),
    [index, seek] = useState(0),
    [playing, play] = useState(false);
  const [contracts, show] = useState(""),
    [balances, updateBalances] = useState<string[]>([]),
    [loading, busy] = useState(false);
  const { online, live, samples } = useLink();
  const [guided, setGuided] = useState(false);
  const active = live.running;
  const old = useRef(false);
  const file = lib.docs.find((d) => d.id === doc);
  const html = file?.name.endsWith(".html");
  const current = active ? live.row : replay.rows[index];
  const row: Row = current || {};
  const stale = active && !!live.row && (!online || !live.recording);
  const fail = (e: Error) => alert(e.message);
  async function refresh(initial = false) {
    const data = await api<Catalog>("library");
    list(data);
    if (initial) {
      const last =
        data.flights
          .slice()
          .reverse()
          .find((f) => f.airborne) || data.flights.at(-1);
      open(
        data.docs.find((d) => d.name === "missions/" + last?.mission + ".md")
          ?.id ||
          data.docs[0]?.id ||
          "",
      );
      A(data.flights[0]?.id || "");
      if (last) {
        if (data.flights.length > 1) B(last.id);
        await history(last.id, true);
      }
    }
  }
  useEffect(() => {
    refresh(true).catch(fail);
  }, []);
  useEffect(() => {
    if (active) play(false);
    if (old.current && !active) {
      load(empty);
      seek(0);
      refresh().catch(fail);
    }
    old.current = active;
  }, [active]);
  useEffect(() => {
    if (!doc || html) return;
    let ignore = false;
    write("");
    fetch("/api/docs/" + doc)
      .then((r) => r.text())
      .then((t) => {
        if (!ignore) write(t);
      })
      .catch(fail);
    return () => {
      ignore = true;
    };
  }, [doc, html]);
  useEffect(() => {
    if (tab !== 2) return;
    let ignore = false;
    const get = (id: string) =>
      id ? api<Flight>("flights/" + id) : Promise.resolve(empty);
    L(empty);
    R(empty);
    Promise.all([get(a), get(b)])
      .then(([x, y]) => {
        if (!ignore) {
          L(x);
          R(y);
        }
      })
      .catch(fail);
    return () => {
      ignore = true;
    };
  }, [tab, a, b]);
  useEffect(() => {
    if (!playing) return;
    const next = replay.rows[index + 1];
    if (!next) {
      play(false);
      return;
    }
    const delay =
      Date.parse(String(next.utc)) - Date.parse(String(replay.rows[index].utc));
    const id = setTimeout(
      () => seek(index + 1),
      Math.min(2000, Math.max(20, delay || 200)),
    );
    return () => clearTimeout(id);
  }, [index, playing, replay]);
  async function history(id: string, preview = false) {
    play(false);
    const flight = await api<Flight>("flights/" + id);
    const peak = flight.rows.reduce(
      (p, r, i) =>
        Number(r.mean_altitude) > Number(flight.rows[p].mean_altitude) ? i : p,
      0,
    );
    load(flight);
    seek(preview ? peak : 0);
    if (!preview) go(0);
  }
  async function register(isVehicle: boolean) {
    const result = await api<{ id: string }>("register", {
      mission,
      revision,
      description,
      vehicle: isVehicle ? vehicle : "",
    });
    await refresh();
    open(result.id);
    describe("");
  }
  function linkDoc(href: string) {
    if (!file) return;
    const path = new URL(href, "http://127.0.0.1/" + file.name).pathname.slice(
      1,
    );
    const target = lib.docs.find((d) => d.name === decodeURIComponent(path));
    if (target) open(target.id);
    else alert("Arquivo fora do catálogo local.");
  }
  async function query() {
    busy(true);
    try {
      const result = await api<{
        text: string;
        utc: string;
        balances: string[];
      }>("contracts");
      updateBalances(result.balances);
      show(new Date(result.utc).toLocaleString("pt-BR") + "\n\n" + result.text);
    } catch (e) {
      updateBalances([]);
      show(String(e));
    } finally {
      busy(false);
    }
  }
  const start = () =>
    api("start", { mission, revision })
      .then(() => go(0))
      .catch(fail);
  const selected =
    mission || String(row.mission || live.selection?.mission || "");
  const mode = active
    ? stale
      ? "Desatualizado"
      : live.recording
        ? "Ao vivo"
        : "Aguardando sinal"
    : current
      ? "Histórico"
      : "Sem voo";
  const status = !online ? "Reconectando ao servidor" : live.status;
  const trouble = !online;
  return (
    <>
      <header>
        <div className="brand">
          <img src="/api/logo" alt="ASA" />
          <div>
            Mission Control<small>ALBARELLI SPACE AGENCY</small>
          </div>
        </div>
        <nav>
          {tabs.map((t, i) => {
            const Icon = icons[i];
            return (
              <button
                key={t}
                aria-current={tab === i ? "page" : undefined}
                onClick={() => go(i)}
              >
                <Icon />
                {t}
              </button>
            );
          })}
        </nav>
        <div className="status">
          <span className={trouble ? "red" : online ? "green" : "warn"}>
            <Radio /> {online ? "Servidor local" : "Sem conexão"}
          </span>
          <small>{online ? "WebSocket conectado" : status}</small>
        </div>
      </header>
      <main>
        {error && (
          <button className="error" onClick={() => alert("")}>
            {error} ×
          </button>
        )}
        <div className="heading">
          <div>
            <div className="eyebrow">
              ASA FLIGHT CONTROL &nbsp; / &nbsp; 0.3.4.2
            </div>
            <h1>
              {
                [
                  "Painel de voo",
                  "Missões e veículos",
                  "Engenharia de voo",
                  "Contratos ativos",
                  "Pilotagem manual",
                ][tab]
              }
            </h1>
          </div>
          <div className="actions">
            <span className={online && live.recording ? "green" : "muted"}>
              <Database /> CSV ·{" "}
              {!online ? "Estado desconhecido" : csvLabel(live)}
            </span>
            {active ? (
              <button
                className="stop"
                onClick={() => api("stop", {}).catch(fail)}
              >
                <Square />
                Encerrar coleta
              </button>
            ) : (
              tab !== 1 && (
                <button className="primary" onClick={() => go(1)}>
                  <Radio />
                  Configurar coleta
                </button>
              )
            )}
          </div>
        </div>
        {tab === 0 && (
          <>
            <Operations live={live} online={online} />
            <section className="strip">
              <div
                className={
                  "badge " + (stale ? "warn" : live.recording ? "green" : "")
                }
              >
                <CircleDot />
                {mode}
              </div>
              <b>{row.mission || "Selecione uma sessão"}</b>
              <ChevronRight />
              <b>{row.vessel || "—"}</b>
              <span>{row.revision || ""}</span>
              <span>{row.body || ""}</span>
              <span>
                {(
                  {
                    flying: "Em voo",
                    landed: "Em solo",
                    pre_launch: "Pré-lançamento",
                  } as Record<string, string>
                )[String(row.situation)] ||
                  row.situation ||
                  ""}
              </span>
              <b className="met">MET &nbsp; {reading(row, "met")} s</b>
              {!active && current && (
                <>
                  <button
                    aria-label={playing ? "Pausar" : "Reproduzir"}
                    onClick={() => {
                      if (index === replay.rows.length - 1) seek(0);
                      play(!playing);
                    }}
                  >
                    {playing ? <Pause /> : <Play />}
                  </button>
                  <input
                    aria-label="Posição no voo"
                    type="range"
                    min={0}
                    max={replay.rows.length - 1}
                    value={index}
                    onChange={(e) => seek(+e.target.value)}
                  />
                  <small>
                    {index + 1} / {replay.rows.length}
                  </small>
                </>
              )}
            </section>
            <Safety key={String(row.session || "idle") + (active ? "-live" : "-history")}
              report={active && online && live.recording ? live.safety : undefined}
              phase={active ? online ? live.phase : "offline" : "history"} row={row} />
            <div className={stale ? "stale" : ""}>
              {stale && (
                <div className="frozen">
                  Última leitura congelada · valores sem atualização
                </div>
              )}
              <FlightBoard
                row={stale ? { ...row, _inactive: 1 } : row}
                history={
                  active
                    ? samples
                    : replay.rows.slice(Math.max(0, index - 299), index + 1)
                }
                events={
                  active || !current
                    ? live.events
                    : replay.messages.slice(0, index + 1)
                }
              />
            </div>
            <Notes
              key={String(row.mission || selected)}
              mission={String(row.mission || selected)}
              row={row}
            />
          </>
        )}
        {tab === 1 && (
          <div className="missions">
            <div className="stack">
              <section>
                <h3>
                  <Orbit />
                  Identificação da missão
                </h3>
                <div className="pair">
                  <label>
                    Missão
                    <input
                      list="missions"
                      placeholder="ASA-003"
                      value={mission}
                      onChange={(e) => select(e.target.value.toUpperCase())}
                    />
                  </label>
                  <datalist id="missions">
                    {lib.missions.map((m) => (
                      <option key={m}>{m}</option>
                    ))}
                  </datalist>
                  <label>
                    Revisão
                    <input
                      value={revision}
                      onChange={(e) => rev(e.target.value)}
                    />
                  </label>
                </div>
                <button
                  className="primary wide"
                  disabled={active || !online || !mission}
                  onClick={start}
                >
                  <Radio />
                  Conectar e gravar
                </button>
                <details>
                  <summary>Nova missão ou revisão de veículo</summary>
                  <label>
                    Nome no KSP
                    <input
                      value={vehicle}
                      onChange={(e) => name(e.target.value)}
                    />
                  </label>
                  <label>
                    Descrição
                    <textarea
                      rows={4}
                      value={description}
                      placeholder="Agência, veículo, revisão, missão, classe, objetivos, controle e propulsão"
                      onChange={(e) => describe(e.target.value)}
                    />
                  </label>
                  <div className="actions">
                    <button onClick={() => register(false).catch(fail)}>
                      Criar missão
                    </button>
                    <button
                      disabled={!vehicle.trim()}
                      onClick={() => register(true).catch(fail)}
                    >
                      Cadastrar veículo
                    </button>
                  </div>
                </details>
              </section>
              <Notes key={selected} mission={selected} row={row} />
              <section>
                <h3>
                  <Database />
                  Histórico de voos
                  <button
                    aria-label="Atualizar"
                    onClick={() => refresh().catch(fail)}
                  >
                    <RefreshCw />
                  </button>
                </h3>
                {!lib.flights.length && <p>Sem sessões locais.</p>}
                {lib.flights
                  .slice()
                  .reverse()
                  .map((f) => (
                    <button
                      className="session"
                      key={f.id}
                      disabled={active}
                      onClick={() => history(f.id).catch(fail)}
                    >
                      <Play />
                      <div>
                        {f.name}
                        <small>{f.count} amostras</small>
                      </div>
                    </button>
                  ))}
                {lib.errors.length > 0 && (
                  <p className="warn">Ignorados · {lib.errors.join(", ")}</p>
                )}
              </section>
            </div>
            <section className="reader">
              <h3>
                <FileText />
                Fichas e relatórios
              </h3>
              <select
                aria-label="Documento"
                value={doc}
                onChange={(e) => open(e.target.value)}
              >
                <Options items={lib.docs} />
              </select>
              {html ? (
                <iframe
                  sandbox=""
                  title="Relatório pós-voo"
                  src={"/api/docs/" + doc}
                />
              ) : (
                <article>
                  <Markdown
                    remarkPlugins={[gfm]}
                    components={{
                      a: ({ href, children }) => (
                        <a
                          href="#"
                          onClick={(e) => {
                            e.preventDefault();
                            if (href) linkDoc(href);
                          }}
                        >
                          {children}
                        </a>
                      ),
                      img: () => null,
                    }}
                  >
                    {md}
                  </Markdown>
                </article>
              )}
            </section>
          </div>
        )}
        {tab === 2 && (
          <>
            <div
              className="subtabs"
              role="group"
              aria-label="Seções da Engenharia"
            >
              {[
                "Visão geral",
                "Corpos celestes",
                "Veículo",
                "Propulsão",
                "Estágios",
                "Segurança",
                "Análise de voo",
                "Simulação",
                "Preparação orbital",
              ].map((title, i) => (
                <button
                  key={title}
                  aria-pressed={engineering === i}
                  onClick={() => section(i)}
                >
                  {title}
                </button>
              ))}
            </div>
            {engineering === 8 && <Readiness />}
            {engineering === 7 && <Simulation flights={lib.flights} />}
            {engineering < 6 && (
              <Intelligence
                key={JSON.stringify([active, online, live.row?.session, live.row?.current_stage, live.phase])}
                session={live.row?.session}
                stage={live.row?.current_stage}
                active={active}
                page={engineering}
                recording={
                  online && (live.recording || live.phase === "paused")
                }
              />
            )}
            {(engineering === 0 || engineering === 6) && (
              <div className="compare">
                {[
                  [a, A, left],
                  [b, B, right],
                ].map(([id, set, f], i) => (
                  <section key={i}>
                    <label className={i ? "warn" : "cyan"}>
                      Voo {i ? "B" : "A"}
                      <select
                        value={String(id)}
                        onChange={(e) => (set as typeof A)(e.target.value)}
                      >
                        <option value="">Selecionar voo</option>
                        <Options items={lib.flights} />
                      </select>
                    </label>
                    <small>{(f as Flight).stats}</small>
                  </section>
                ))}
              </div>
            )}
            {engineering === 6 && (
              <>
                <p>
                  Tempo MET em segundos · Interrupções acima de 0,5 s UT ·
                  Atitude 0.1.0 relativa ao astro, incompatível com a local
                </p>
                <div className="charts">
                  {plots.map((k) => (
                    <Plot key={k} k={k} groups={[left.rows, right.rows]} />
                  ))}
                </div>
                <div className="compare">
                  {[left, right].map((f, i) => (
                    <Events key={i} messages={f.messages} />
                  ))}
                </div>
              </>
            )}
          </>
        )}
        {tab === 3 && (
          <>
            <section className="contracts">
              <h3>
                <Satellite />
                Economia e objetivos · kRPC
              </h3>
              <p>
                Fonte · API kRPC, consulta pontual de contratos ativos e saldos.
                N/D significa indisponível. O estado de um objetivo não confirma
                o cumprimento do contrato. Nenhum resultado é inferido da
                telemetria ou das observações manuais. Altitude e velocidade
                aparecem quando informadas no texto dos objetivos. A API não
                fornece limites universais ou percentual de conclusão.
              </p>
              <button className="primary" disabled={loading} onClick={query}>
                <RefreshCw />
                {loading ? "Consultando…" : "Consultar kRPC"}
              </button>
              <div className="balances">
                {["Fundos", "Ciência", "Reputação"].map((label, i) => (
                  <div className="value" key={label}>
                    <span>{label}</span>
                    <strong>{balances[i] ?? "N/D"}</strong>
                  </div>
                ))}
              </div>
              <pre>
                {contracts ||
                  "Conecte o servidor kRPC no jogo para consultar os contratos ativos."}
              </pre>
            </section>
            <Conditions live={live} online={online} />
          </>
        )}
        {guided && tab !== 4 && <button className="handoff" onClick={() => go(4)}>
          Orientação ativa · Pilotagem / Esc para cancelar
        </button>}
        {(tab === 4 || guided) && <div hidden={tab !== 4}>
          <Pilot live={live} online={online} onGuided={setGuided} />
        </div>}
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(<App />);
