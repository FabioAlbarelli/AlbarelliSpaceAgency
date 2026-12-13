import { useEffect, useState } from "react";
import { ListChecks } from "lucide-react";
import { api, Live, numeric, fmt } from "./model";

type Condition = {
  component: string;
  body: string;
  situation: "ground" | "flight";
  low: number | null;
  high: number | null;
  slow: number | null;
  fast: number | null;
  note: string;
};
type Inventory = {
  session: string;
  parts: { name: string; title: string }[] | null;
};
function band(
  value: number | null,
  low: number | null,
  high: number | null,
  unit: string,
) {
  const usable = value !== null && Number.isFinite(value);
  const ok =
    usable && (low == null || value >= low) && (high == null || value <= high);
  return (
    <span className={usable ? (ok ? "green" : "warn") : "muted"}>
      {usable ? fmt(value) + " " + unit : "N/D"}
      <small>
        Alvo {low ?? "—"} a {high ?? "—"} {unit}
      </small>
    </span>
  );
}

export function Conditions({ live, online }: { live: Live; online: boolean }) {
  const [items, set] = useState<Condition[]>([]),
    [inventory, parts] = useState<Inventory | null>(null);
  const [message, notify] = useState(""),
    [ready, loaded] = useState(false);
  const fresh = !!(live.recording && online && live.row);
  const row = fresh ? live.row! : {};
  useEffect(() => {
    api<Condition[]>("conditions")
      .then((x) => {
        set(x);
        loaded(true);
      })
      .catch(() => notify("Não foi possível ler os critérios."));
  }, []);
  useEffect(() => {
    let done = false;
    parts(null);
    if (!fresh) return;
    const update = () =>
      api<Inventory>("parts")
        .then((p) => {
          if (!done) parts(p);
        })
        .catch(() => {
          if (!done) parts(null);
        });
    update();
    const timer = setInterval(update, 2000);
    return () => {
      done = true;
      clearInterval(timer);
    };
  }, [fresh, row.session, row.current_stage]);
  function change(i: number, patch: Partial<Condition>) {
    set(items.map((x, j) => (i === j ? { ...x, ...patch } : x)));
    notify("Alterações locais ainda não salvas");
  }
  const normalize = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, "");
  return (
    <section className="conditions">
      <h3>
        <ListChecks />
        Condições manuais · estimativa local
      </h3>
      <p>
        Fonte inicial · coordenação, 169.624 fundos, 48,4 de ciência e dois
        contratos pendentes. Estes dados não são saldos ao vivo. As faixas usam
        ASL e velocidade de superfície. A presença é estimada pelo nome da peça.
        Confira cada objetivo no jogo.
      </p>
      {items.map((x, i) => {
        const tokens = x.component
          .toLowerCase()
          .split(/\s+/)
          .map(normalize)
          .filter(Boolean);
        const present =
          inventory?.session === row.session &&
          inventory?.parts &&
          tokens.length
            ? inventory.parts.some((p) =>
                tokens.every((t) =>
                  normalize(p.name + " " + p.title).includes(t),
                ),
              )
            : null;
        const ground = ["pre_launch", "landed"].includes(String(row.situation));
        const situation =
          x.situation === "ground" ? ground : row.situation === "flying";
        return (
          <section className="criterion" key={i}>
            <b>
              {x.component} · {x.body} ·{" "}
              {x.situation === "flight" ? "em voo" : "em solo"}
            </b>
            <div className="criteria">
              <span
                className={
                  row.body && row.body === x.body && situation
                    ? "green"
                    : "muted"
                }
              >
                {row.body || "N/D"} · {row.situation || "N/D"}
                <small>Astro e situação</small>
              </span>
              {x.low != null || x.high != null
                ? band(numeric(row, "mean_altitude"), x.low, x.high, "m")
                : null}
              {x.slow != null || x.fast != null
                ? band(numeric(row, "speed"), x.slow, x.fast, "m/s")
                : null}
              <span className={present ? "green" : "muted"}>
                {present === null
                  ? "N/D"
                  : present
                    ? "Correspondência encontrada"
                    : "Sem correspondência"}
                <small>Peça · inventário ao vivo</small>
              </span>
            </div>
            {x.note && <p>{x.note}</p>}
            <details>
              <summary>Editar condições</summary>
              <div className="criteria">
                <label>
                  Componente
                  <input
                    value={x.component}
                    onChange={(e) => change(i, { component: e.target.value })}
                  />
                </label>
                <label>
                  Astro
                  <input
                    value={x.body}
                    onChange={(e) => change(i, { body: e.target.value })}
                  />
                </label>
                <label>
                  Situação
                  <select
                    value={x.situation}
                    onChange={(e) =>
                      change(i, {
                        situation: e.target.value as Condition["situation"],
                      })
                    }
                  >
                    <option value="flight">Em voo</option>
                    <option value="ground">Em solo</option>
                  </select>
                </label>
                {(["low", "high", "slow", "fast"] as const).map((k, j) => (
                  <label key={k}>
                    {
                      [
                        "Altitude mínima (m)",
                        "Altitude máxima (m)",
                        "Velocidade mínima (m/s)",
                        "Velocidade máxima (m/s)",
                      ][j]
                    }
                    <input
                      type="number"
                      value={x[k] ?? ""}
                      onChange={(e) =>
                        change(i, {
                          [k]: e.target.value === "" ? null : +e.target.value,
                        })
                      }
                    />
                  </label>
                ))}
                <label>
                  Observação
                  <input
                    value={x.note}
                    onChange={(e) => change(i, { note: e.target.value })}
                  />
                </label>
              </div>
              <button
                onClick={() => {
                  set(items.filter((_, j) => i !== j));
                  notify("Salve para confirmar a remoção local.");
                }}
              >
                Remover condição local
              </button>
            </details>
          </section>
        );
      })}
      <div className="actions">
        <button
          disabled={!ready}
          onClick={() => {
            set([
              ...items,
              {
                component: "Novo componente",
                body: "Kerbin",
                situation: "flight",
                low: null,
                high: null,
                slow: null,
                fast: null,
                note: "",
              },
            ]);
            notify("Edite o novo componente antes de salvar.");
          }}
        >
          Adicionar condição
        </button>
        <button
          className="primary"
          disabled={!ready}
          onClick={() =>
            api("conditions", items)
              .then(() => notify("Critérios salvos localmente"))
              .catch(() => notify("Verifique os campos e intervalos."))
          }
        >
          Salvar condições
        </button>
        <small>{message}</small>
      </div>
    </section>
  );
}
