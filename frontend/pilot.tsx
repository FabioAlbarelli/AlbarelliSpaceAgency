import { useEffect, useRef, useState } from "react";
import {
  Gauge,
  Joystick,
  LockKeyhole,
  ShieldAlert,
  SlidersHorizontal,
  ClipboardList,
  Layers3,
} from "lucide-react";
import { Live, Row, fmt, reading } from "./model";
import { Horizon, Value } from "./instruments";
import "./pilot.css";
import { Ascent, type Plan } from "./ascent";

type CommandValue = number | boolean;
type Frame = {
  guidance?: Plan; mode?: string; approved?: boolean; preflight?: boolean;
  launch?: string | null; launch_block?: string;
  telemetry?: Row | null;
  state: string;
  reason: string;
  ready: boolean;
  mine: boolean;
  busy: boolean;
  ticket: string;
  vessel_id: string | null;
  identity: Row;
  log_error: boolean;
  requested: Record<string, CommandValue>;
  observed: Record<string, CommandValue | null>;
  confirm: [string, number] | null;
  engines:
    | { index: number; name: string; kind: string; throttle_locked?: boolean }[]
    | null;
  recent: {
    id: string;
    utc: string;
    origin: string;
    command: string;
    requested: CommandValue | null;
    observed: CommandValue | null;
    result: string;
    reason: string;
  }[];
};
const axes = ["pitch", "yaw", "roll"];
const systems = {
  sas: "SAS",
  rcs: "RCS",
  gear: "Trem de pouso",
  brakes: "Freios",
  lights: "Luzes",
};
const titles: Record<string, string> = {
  ...systems,
  stage: "Estágio",
  arm: "Armar",
  activate: "Ativar",
  launch: "Lançamento",
  release: "Liberar",
  prepare: "Preparar estágio",
  throttle: "Potência",
  pitch: "Pitch",
  roll: "Roll",
  yaw: "Yaw",
};
function display(value: unknown, key: string) {
  if (typeof value === "boolean") return value ? "Ligado" : "Desligado";
  if (typeof value !== "number" || !Number.isFinite(value)) return "N/D";
  if (key === "throttle") return fmt(value * 100, 1) + "%";
  return key === "stage" ? String(value) : fmt(value);
}

function isGuided(f: Frame | null) {
  return !!f?.mine && (f.mode === "assist" || f.mode === "auto");
}

function usePilot() {
  const [frame, set] = useState<Frame | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const seq = useRef(0);
  const last = useRef<Frame | null>(null);
  function send(action: string, value?: CommandValue, confirmation?: string, options?: object) {
    const ws = socket.current;
    if (!ws || ws.readyState !== WebSocket.OPEN || !frame) return;
    ws.send(
      JSON.stringify({
        ...options,
        action,
        value,
        confirmation,
        ticket: frame.ticket,
        seq: ++seq.current,
      }),
    );
  }
  useEffect(() => {
    let disposed = false,
      timer = 0,
      received = 0;
    function connect() {
      const ws = new WebSocket(
        "ws://" + location.host + "/api/pilot",
        "asa-pilot-v1",
      );
      socket.current = ws;
      received = performance.now();
      ws.onmessage = (e) => {
        if (disposed || ws !== socket.current) return;
        received = performance.now();
        last.current = JSON.parse(e.data);
        set(last.current);
      };
      ws.onclose = () => {
        if (disposed) return;
        set(null);
        last.current = null;
        timer = window.setTimeout(connect, 1200);
      };
    }
    function release(trigger: string) {
      const ws = socket.current;
      if (last.current?.mine && ws?.readyState === WebSocket.OPEN) {
        ws.send(
          JSON.stringify({
            action: "release", trigger,
            seq: ++seq.current,
            ticket: last.current.ticket,
          }),
        );
      }
    }
    function hidden() {
      if (document.hidden && !isGuided(last.current)) release("hidden");
    }
    function blur() {
      if (!isGuided(last.current)) release("blur");
    }
    function escape(e: KeyboardEvent) {
      if (e.key === "Escape") release("escape");
    }
    const pageHide = () => release("pagehide");
    connect();
    const heartbeat = setInterval(() => {
      const f = last.current,
        ws = socket.current;
      if (!ws || isGuided(f)) return;
      if (performance.now() - received > 1100) {
        release("timeout");
        ws.close();
        return;
      }
      if (f?.mine && ws.readyState === WebSocket.OPEN) {
        if (document.hidden) {
          release("hidden");
          return;
        }
        ws.send(
          JSON.stringify({
            action: "heartbeat",
            ticket: f.ticket,
            seq: ++seq.current,
          }),
        );
      }
    }, 350);
    window.addEventListener("blur", blur);
    window.addEventListener("keydown", escape);
    document.addEventListener("visibilitychange", hidden);
    window.addEventListener("pagehide", pageHide);
    return () => {
      disposed = true;
      release("unmount");
      socket.current?.close();
      clearInterval(heartbeat);
      clearTimeout(timer);
      window.removeEventListener("blur", blur);
      window.removeEventListener("keydown", escape);
      document.removeEventListener("visibilitychange", hidden);
      window.removeEventListener("pagehide", pageHide);
    };
  }, []);
  return { frame, send };
}

function engineValues(r: Row) {
  try {
    return JSON.parse(String(r.engine_throttle || "{}")) || {};
  } catch {
    return {};
  }
}

export function Pilot({ live, online, onGuided }: { live: Live; online: boolean; onGuided: (active: boolean) => void }) {
  const { frame: f, send } = usePilot();
  const guided = isGuided(f);
  useEffect(() => onGuided(guided), [guided, onGuided]);
  const monitored = live.running && live.row ? live.row : null;
  const same = !!monitored?.session && monitored.session === f?.identity.session;
  const backup = !online && same && f?.mine && f.ready &&
    f.telemetry?.session === f.identity.session ? f.telemetry : null;
  const row = backup ?? monitored ?? {};
  const match = same && f?.ready && (online ? live.recording : !!backup);
  const fault = !same ? "session" : online ? (!live.recording && "recording") : (!backup && "monitor");
  useEffect(() => {
    if (f?.mine && !guided && fault) send("release", undefined, undefined, { trigger: fault });
  }, [fault, f?.mine, guided]);
  const mine = !!f?.mine;
  const active = !!match && mine && f?.state === "CONTROLE REMOTO ATIVO";
  const needsGO = row.situation === "pre_launch" || (row.vessel === "ASA Explorer III" && Number(row.current_stage) >= 2);
  const allowed = active && (!needsGO || f?.approved === true);
  const manual = allowed && (!f?.mode || f.mode === "observer");
  const powerAllowed = manual || (allowed && f?.mode === "assist");
  const armed = mine && f?.state === "CONTROLE REMOTO ARMADO";
  const stage = f?.observed.stage;
  const engine = engineValues(row);
  const [draft, edit] = useState<Record<string, number>>({});
  useEffect(() => edit({}), [active, f?.identity.session]);
  const power =
    draft.throttle ??
    (typeof row.throttle === "number" ? Math.round(row.throttle * 100) : 0);
  const status = !f
    ? "Canal indisponível"
    : f.log_error
      ? "Falha na caixa-preta"
      : f.busy && !mine
        ? "Outra aba detém a autoridade"
        : f.reason;
  return (
    <div className="pilot">
      <section className="authority">
        <div>
          <small>Autoridade de controle</small>
          <strong
            className={
              f?.state === "FALHA" || !f
                ? "red"
                : active
                  ? "green"
                  : armed
                    ? "warn"
                    : "cyan"
            }
          >
            {f?.state || "SEM COMUNICAÇÃO"}
          </strong>
          <small role="status">{status}</small>
          {guided && <small className="warn">Backend · {f?.mode === "auto" ? "Automático" : "Assistido"} · SAS ligado no KSP cancela</small>}
          {backup && <small className="warn">Monitor reconectando · dados de Pilotagem</small>}
        </div>
        <div className="target">
          <b>
            {row.mission || "Sem coleta ao vivo"} ·{" "}
            {row.vessel || "Sem veículo"} {row.revision}
          </b>
          <small>
            Veículo kRPC {f?.vessel_id || "—"} · MET {reading(row, "met")} s
          </small>
          <small>Sessão {row.session || "—"}</small>
        </div>
        <div className="actions">
          {!active &&
            (armed ? (
              <button
                className="primary"
                disabled={!match}
                onClick={() => send("activate", true)}
              >
                Ativar controle
              </button>
            ) : (
              <button
                disabled={!match || !!f?.busy}
                onClick={() => send("arm", true)}
              >
                <LockKeyhole />
                Armar controle
              </button>
            ))}
          <button
            className="handoff"
            disabled={!mine}
            onClick={() => send("release", undefined, undefined, { trigger: "button" })}
          >
            <ShieldAlert />
            Liberar ao jogador · Esc
          </button>
        </div>
      </section>
      <p className="safety">
        {!match
          ? "Inicie uma coleta em Missões e confira o veículo. Histórico não habilita comandos. "
          : ""}
        Ao liberar ou perder contato, o ASA tenta zerar os eixos usados. A
        potência e os sistemas mantêm o último ajuste. Confira o jogo ao
        reassumir.
      </p>
      {row.situation === "pre_launch" && row.mission === "ASA-011" && !f?.busy &&
        <section className="actions">
          <button className="primary" disabled={!match || f?.launch_block !== "" || f.log_error}
            onClick={() => send("launch", true, undefined, { session: row.session })}>
            Executar lançamento
          </button>
          <small>{f?.launch_block || "Ao clicar, confirmo o plano de recuperação e autorizo ignição, separação e ascensão até Ap 100 km. Sem circularização."}</small>
        </section>}
      <Ascent launch={f?.launch} key={String(row.session)+String(row.current_stage)} row={row} active={active}
        plan={match ? f?.guidance : undefined} mode={f?.mode} approved={match && f?.approved}
        preflight={match && f?.preflight} send={send}/>
      <div className="pilot-grid">
        <section>
          <h3>
            <Gauge />
            Potência principal
          </h3>
          <div className="pilot-body">
            <div className="duo">
              <span>
                Solicitada<b>{display(f?.requested.throttle, "throttle")}</b>
              </span>
              <span>
                Observada
                <b>
                  {display(
                    match ? f.observed.throttle : row.throttle,
                    "throttle",
                  )}
                </b>
              </span>
            </div>
            <label>
              Seleção · {power}%
              <input
                aria-label="Potência"
                disabled={!powerAllowed}
                type="range"
                min={0}
                max={100}
                value={power}
                onChange={(e) => edit({ ...draft, throttle: +e.target.value })}
              />
            </label>
            <div className="presets">
              {[0, 25, 50, 75, 100].map((n) => (
                <button
                  key={n}
                  disabled={!powerAllowed}
                  onClick={() => {
                    edit({ ...draft, throttle: n });
                    send("throttle", n / 100);
                  }}
                >
                  {n}%
                </button>
              ))}
            </div>
            <button
              className="wide primary"
              disabled={!powerAllowed || draft.throttle == null}
              onClick={() => send("throttle", power / 100)}
            >
              Aplicar seleção · {power}%
            </button>
            <small>Os atalhos percentuais enviam imediatamente.</small>
            <div className="pilot-metrics">
              {["thrust", "twr", "acceleration"].map((k) => (
                <Value key={k} row={row} k={k} />
              ))}
            </div>
            <small>MOTORES · ajuste observado</small>
            {f?.engines?.length ? (
              f.engines.map((m) => (
                <p key={m.index}>
                  {m.name} · {display(engine[m.index], "throttle")}
                  <small>{m.kind}</small>
                </p>
              ))
            ) : (
              <p>
                {f?.engines
                  ? "Nenhum motor listado"
                  : "Inventário indisponível"}
              </p>
            )}
          </div>
        </section>
        <section>
          <h3>
            <Joystick />
            Atitude manual
          </h3>
          <div className="pilot-body">
            {axes.map((key) => {
              const v = draft[key] ?? 0;
              return (
                <div className="axis" key={key}>
                  <label>
                    {titles[key]} <b>{fmt(v)}</b>
                    <input
                      type="range"
                      aria-label={titles[key]}
                      min="-1"
                      max="1"
                      step=".01"
                      disabled={!manual}
                      value={v}
                      onChange={(e) =>
                        edit({ ...draft, [key]: +e.target.value })
                      }
                    />
                  </label>
                  <button disabled={!manual} onClick={() => send(key, v)}>
                    Aplicar {titles[key]}
                  </button>
                  <small>
                    Solicitado {display(f?.requested[key], key)} · Observado{" "}
                    {display(f?.observed[key], key)}
                  </small>
                </div>
              );
            })}
            <button
              disabled={!manual}
              className="wide"
              onClick={() => {
                edit({ ...draft, pitch: 0, yaw: 0, roll: 0 });
                send("neutral");
              }}
            >
              Neutralizar os três eixos
            </button>
            <small>
              −1 a +1 · O comando permanece até nova aplicação, neutro ou
              liberação. A leitura combina jogador, trim e SAS.
            </small>
          </div>
        </section>
        <Horizon row={row} />
        <section>
          <h3>
            <SlidersHorizontal />
            Sistemas
          </h3>
          <div className="pilot-body">
            {Object.entries(systems).map(([key, title]) => {
              const value = f?.observed[key];
              return (
                <div className="system" key={key}>
                  <span>
                    {title}
                    <small>{display(value, key)}</small>
                  </span>
                  <button
                    disabled={!manual || typeof value !== "boolean"}
                    onClick={() => send(key, !value)}
                  >
                    {value === true ? "Desligar" : "Ligar"}
                  </button>
                </div>
              );
            })}
            <h3>
              <Layers3 />
              Estágio atual kRPC {display(stage, "stage")}
            </h3>
            {f?.confirm ? (
              <>
                <p className="warn">
                  Confirmar avanço a partir de {f.confirm[1]}? Ação individual,
                  sem desfazer. Expira em 6 s.
                </p>
                <button
                  className="handoff wide"
                  disabled={!manual}
                  onClick={() => send("stage", f.confirm![1], f.confirm![0])}
                >
                  Confirmar próximo estágio
                </button>
              </>
            ) : (
              <button
                className="wide"
                disabled={!manual || typeof stage !== "number" || stage <= 0}
                onClick={() => send("prepare", Number(stage))}
              >
                Preparar próximo estágio
              </button>
            )}
            <small>Após um acionamento, confira a nave e rearme.</small>
          </div>
        </section>
      </div>
      <section className="journal">
        <h3>
          <ClipboardList />
          Caixa-preta · últimas operações
        </h3>
        {f?.recent.length ? (
          <table>
            <thead>
              <tr>
                {[
                  "UTC",
                  "Comando",
                  "Solicitado",
                  "Observado",
                  "Resultado",
                  "Detalhe",
                ].map((s) => (
                  <th key={s}>{s}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {f.recent.map((x, i) => (
                <tr key={x.id + i}>
                  <td>{x.utc.slice(11, 23)}</td>
                  <td>{titles[x.command] || x.command}</td>
                  <td>{display(x.requested, x.command)}</td>
                  <td>{display(x.observed, x.command)}</td>
                  <td>{x.result}</td>
                  <td>{x.reason}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p>Nenhum comando nesta execução.</p>
        )}
      </section>
    </div>
  );
}
