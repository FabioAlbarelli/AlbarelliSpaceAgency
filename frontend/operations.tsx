import { useEffect, useState } from "react";
import { api, Live, Row, numeric } from "./model";
import { NotebookPen } from "lucide-react";

const states: Record<string, [string, string, string]> = {
  idle: ["Não consultado", "Inativo", "Sem coleta"],
  connecting: ["Conectando", "Não iniciado", "Configurado"],
  configured: ["Conectado", "Preparando", "Configurado"],
  no_vehicle: ["Conectado", "Sem gravação", "Sem veículo ativo"],
  disconnected: ["Sem conexão", "Interrompido", "Sem sinal"],
  waiting: ["Conectado", "Aberto · sem nova linha", "Aguardando UT"],
  recording: ["Conectado", "Gravando", "Recebendo"],
  paused: ["Conectado", "Aberto · em pausa", "Pausa no jogo"],
  stale: ["Último contato OK", "Sem nova linha", "Desatualizado"],
  error: ["Verificar enlace", "Interrompido", "Erro de atualização"],
};
export function Operations({ live, online }: { live: Live; online: boolean }) {
  const phase = live.phase || (live.recording ? "recording" : "idle");
  const [link, csv, flow] = states[phase] || states.error;
  const [game, setGame] = useState<boolean | null>(null);
  useEffect(() => {
    if (!online || !["idle", "disconnected"].includes(phase)) {
      setGame(null);
      return;
    }
    let active = true;
    const check = () =>
      api<{ present: boolean | null }>("game")
        .then((r) => {
          if (active) setGame(r.present);
        })
        .catch(() => {
          if (active) setGame(null);
        });
    check();
    const timer = setInterval(check, 10000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [online, phase]);
  const presence =
    game == null
      ? "KSP não verificado"
      : game
        ? "KSP detectado"
        : "KSP x64 não detectado";
  const problem = !online || ["disconnected", "error", "stale"].includes(phase);
  return (
    <section className="ops" aria-label="Estado da coleta">
      <div>
        <small>kRPC</small>
        {online ? link : "Desconhecido"}
      </div>
      <div>
        <small>Fluxo ao vivo</small>
        <b
          className={problem ? "red" : phase === "recording" ? "green" : "warn"}
        >
          {online ? flow : "WebSocket offline"}
        </b>
      </div>
      <div>
        <small>Última amostra ao vivo</small>
        {live.age == null
          ? "Nenhuma"
          : (online ? "há " : "há pelo menos ") +
            live.age.toFixed(1).replace(".", ",") +
            " s"}
      </div>
      <div>
        <small>Arquivo CSV</small>
        {online ? csv : "Estado desconhecido"}
      </div>
      <div className="reason">
        <small>Diagnóstico</small>
        {!online
          ? "Tentando reconectar ao servidor local. O estado da coleta é desconhecido."
          : phase === "idle"
            ? "Servidor ativo · " + presence
            : phase === "disconnected"
              ? presence + " · kRPC indisponível · nova tentativa em 3 s"
              : live.status}
      </div>
    </section>
  );
}

type Note = {
  mission: string;
  session: string;
  utc: string;
  met: number | null;
  text: string;
};
export function Notes({ mission, row }: { mission: string; row: Row }) {
  const draft = "asa-note-" + mission;
  const [items, set] = useState<Note[]>([]),
    [text, edit] = useState(() => sessionStorage.getItem(draft) || ""),
    [message, status] = useState("");
  const [sending, lock] = useState(false);
  const valid = /^ASA-[0-9]{3,12}$/.test(mission);
  const linked = mission === row.mission && !!row.session;
  useEffect(() => {
    let alive = true;
    set([]);
    status("");
    if (valid)
      api<Note[]>("notes/" + mission)
        .then((data) => {
          if (alive) set(data);
        })
        .catch(() => {
          if (alive) status("Histórico indisponível");
        });
    return () => {
      alive = false;
    };
  }, [mission, valid]);
  async function save() {
    lock(true);
    try {
      const item = await api<Note>("notes", {
        mission,
        text,
        session: linked ? row.session : "",
        met: linked ? numeric(row, "met") : null,
      });
      set((old) => [item, ...old.filter((n) => n.utc !== item.utc)]);
      sessionStorage.removeItem(draft);
      edit("");
      status("Observação salva localmente");
    } catch (e) {
      status(String(e));
    } finally {
      lock(false);
    }
  }
  return (
    <section className="notes">
      <h3>
        <NotebookPen />
        Observações manuais · {valid ? mission : "selecione uma missão"}
      </h3>
      {valid && (
        <>
          <label>
            {linked
              ? "Sessão " +
                String(row.session).slice(0, 8) +
                " · MET no momento de salvar"
              : "Registro da missão"}
            <textarea
              rows={2}
              value={text}
              maxLength={4000}
              placeholder="Anote uma discrepância, ocorrência ou confirmação da coordenação"
              disabled={sending}
              onChange={(e) => {
                edit(e.target.value);
                sessionStorage.setItem(draft, e.target.value);
              }}
            />
          </label>
          <button disabled={!text.trim() || sending} onClick={save}>
            Salvar observação
          </button>
          <small role="status">{message}</small>
          {items.map((n) => (
            <p key={n.utc}>
              <small>
                Manual · {new Date(n.utc).toLocaleString("pt-BR")}{" "}
                {n.session && " · " + n.session.slice(0, 8)}{" "}
                {n.met != null && " · MET " + n.met.toFixed(2) + " s"}
              </small>
              {n.text}
            </p>
          ))}
        </>
      )}
    </section>
  );
}
export function csvLabel(live: Live) {
  return (
    states[live.phase || (live.recording ? "recording" : "idle")]?.[1] ||
    "Desconhecido"
  );
}
