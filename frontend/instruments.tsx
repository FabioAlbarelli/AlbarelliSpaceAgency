import { memo } from "react";
import {
  Activity,
  Compass,
  ListTree,
  Gauge,
  BatteryMedium,
} from "lucide-react";
import { Row, numeric, reading, fmt, resources, metrics } from "./model";

import { attitude, gridPath, horizonPath } from "./attitude";

export function Value({ row, k }: { row: Row; k: string }) {
  const [label, unit] = metrics[k] || [k, ""];
  const value = reading(row, k);
  const polar =
    ["heading", "roll"].includes(k) && Math.abs(Number(row.pitch)) > 85;
  const suspect =
    polar ||
    (k === "mass" &&
      (/verificar massa/.test(String(row.events)) || Number(row.mass) === 0));
  const delayed = String(row.stale || "")
    .split("|")
    .some((key) => key === k || key === "resource_" + k);
  const state =
    value === "N/D"
      ? "missing"
      : value === "Inválido"
        ? "invalid"
        : delayed
          ? "delayed"
          : suspect
            ? "suspect"
            : k === "twr"
              ? "estimated"
              : "valid";
  return (
    <div className={"value " + state} data-quality={state}>
      <span>
        {label}{" "}
        {state === "delayed" && (
          <em title="Mais de 2 s sem callback. O valor pode estar constante ou o sensor pode ter parado.">
            {row._inactive ? "Antigo · fluxo parado" : ["mass","current_stage","throttle","situation","thrust","available_thrust"].includes(k) || String(k).startsWith("resource_") ? "Possível constante" : "Sem renovação >2 s"}
          </em>
        )}
        {state === "suspect" && <em>Verificar</em>}
        {state === "estimated" && <em>Estimado</em>}
      </span>
      <strong>
        {value}{" "}
        {state !== "missing" && state !== "invalid" && <small>{unit}</small>}
      </strong>
    </div>
  );
}

const headings = Array.from({ length: 12 }, (_, i) => i * 30);
const labels = [
  "N",
  "030",
  "060",
  "L",
  "120",
  "150",
  "S",
  "210",
  "240",
  "O",
  "300",
  "330",
];
export function Horizon({ row }: { row: Row }) {
  const basis = attitude(row);
  const old = row.version === "0.1.0";
  const polar = basis && Math.abs(basis.pitch) > 85;
  const horizon = horizonPath(basis?.pitch || 0);
  return (
    <section className="attitude">
      <h3>
        <Compass />
        Atitude local <small>{old ? "Astro" : "Superfície"}</small>
      </h3>
      <svg
        viewBox="-136 -136 272 272"
        aria-label="Horizonte artificial"
        data-basis={!basis ? "none" : basis.estimated ? "euler" : "axes"}
      >
        <defs>
          <clipPath id="ball">
            <circle r="108" />
          </clipPath>
          <radialGradient id="shade" cx="45%" cy="40%" r="64%">
            <stop stopColor="#dcefff" stopOpacity=".1" />
            <stop offset=".7" stopColor="#061731" stopOpacity=".08" />
            <stop offset="1" stopColor="#010e21" stopOpacity=".72" />
          </radialGradient>
        </defs>
        <circle r="129" fill="#071321" stroke="#344b64" />
        {Array.from({ length: 72 }, (_, i) => (
          <path
            key={i}
            transform={"rotate(" + i * 5 + ")"}
            d={"M0 -125v" + (i % 6 === 0 ? 12 : 5)}
            stroke={i % 6 ? "#587590" : "white"}
            strokeWidth={i % 6 ? 1 : 2}
          />
        ))}
        {basis ? (
          <g clipPath="url(#ball)">
            <circle r="108" fill="#a55a32" />
            <g transform={"rotate(" + basis.tilt + ")"} data-testid="horizon">
              <path d={horizon + "A108 108 0 0 0 -108 0Z"} fill="#246bac" />
              <path d={horizon} fill="none" stroke="white" strokeWidth="2.3" />
            </g>
            {headings.map((h, i) => (
              <path
                key={h}
                d={gridPath(basis, h, true)}
                fill="none"
                stroke={i ? "#eaf7ff" : "#ff6a75"}
                strokeOpacity={i ? 0.45 : 1}
                strokeWidth={i ? 0.65 : 2.6}
              />
            ))}
            {[-75, -60, -45, -30, -15, 15, 30, 45, 60, 75].map((p) => (
              <path
                key={p}
                d={gridPath(basis, p, false)}
                fill="none"
                stroke="#eaf7ff"
                strokeWidth={p % 30 ? 0.6 : 1.25}
                strokeOpacity=".82"
                strokeDasharray={p < 0 ? "4 2" : undefined}
              />
            ))}
            <circle r="108" fill="url(#shade)" />
            {headings.map((h, i) => {
              const { x, y, z } = basis.project(0, h);
              return (
                z > 0.29 && (
                  <g key={h} transform={`translate(${x},${y})`}>
                    <rect
                      x="-11"
                      y="-7"
                      width="22"
                      height="14"
                      rx="3"
                      fill={i ? "#102338" : "#bc3044"}
                    />
                    <text
                      textAnchor="middle"
                      y="3.5"
                      fontSize="10"
                      fill="white"
                    >
                      {labels[i]}
                    </text>
                  </g>
                )
              );
            })}
            {[-90, -60, -30, 30, 60, 90].flatMap((p) =>
              (Math.abs(p) === 90 ? [0] : [0, 90, 180, 270]).map((h) => {
                const { x, y, z } = basis.project(p, h);
                return (
                  z > 0.42 && (
                    <text
                      key={p + "-" + h}
                      x={x}
                      y={y + 3}
                      fontSize="10"
                      textAnchor="middle"
                      fill="#fff"
                      stroke="#092039"
                      strokeWidth="2.2"
                      paintOrder="stroke"
                    >
                      {p > 0 ? "+" : ""}
                      {p}
                    </text>
                  )
                );
              }),
            )}
            <path
              d="M-61 0H-23l7 9 M61 0H23l-7 9 M-5 0h10"
              stroke="#201807"
              strokeWidth="6"
              fill="none"
            />
            <path
              d="M-61 0H-23l7 9 M61 0H23l-7 9 M-5 0h10"
              stroke="#ffd15b"
              strokeWidth="3.5"
              fill="none"
            />
          </g>
        ) : (
          <text textAnchor="middle" fill="#f7bf5b" fontSize="12">
            {old ? "Referencial legado" : "Sem atitude válida"}
          </text>
        )}
        <path d="M0 -110l-6 -11h12Z" fill="#ffd15b" />
      </svg>
      <div className="caption">
        {old
          ? "Atitude do astro"
          : basis
            ? basis.estimated
              ? "Euler · estimado"
              : "Eixos locais · kRPC"
            : "N/D"}
        {polar && <span className="warn"> · rumo e roll incertos</span>}
      </div>
      <div className="angles">
        {["pitch", "heading", "roll"].map((k) => (
          <Value key={k} row={row} k={k} />
        ))}
      </div>
    </section>
  );
}

export const Plot = memo(function Plot({
  groups,
  k,
  cursor,
  horizontal = false,
  simulated = 0,
  residual = false,
  markers = [],
  boundary = null,
}: {
  residual?: boolean;
  markers?: { time: number; name: string }[];
  boundary?: number | null;
  simulated?: number;
  horizontal?: boolean;
  groups: Row[][];
  k: string;
  cursor?: number;
}) {
  const lines = groups.map((rows) =>
    rows.map((r) => {
      const delayed = String(r.stale || "").split("|");
      return [
        numeric(r, horizontal ? "distance" : "met"),
        delayed.includes("met") || (k !== "mass" && delayed.includes(k))
          ? null
          : residual && r[k] != null
            ? Number(r[k])
            : numeric(r, k),
        numeric(r, "ut"),
        Number(r.gap || 0),
        Number(delayed.includes(k)),
      ];
    }),
  );
  const valid = lines
    .flat()
    .filter((v) => v.every(Number.isFinite)) as number[][];
  let lo = Infinity,
    hi = -Infinity,
    start = Infinity,
    end = -Infinity;
  for (const [t, y] of valid) {
    lo = Math.min(lo, y);
    hi = Math.max(hi, y);
    start = Math.min(start, t);
    end = Math.max(end, t);
  }
  if (hi === lo) {
    hi++;
    lo--;
  }
  const X = (t: number) => 62 + (398 * (t - start)) / (end - start || 1);
  const Y = (y: number) => 12 + (117 * (hi - y)) / (hi - lo);
  return (
    <section className="plot">
      <h3>
        <Activity />
        {residual ? "Δ " : ""}
        {horizontal
          ? "Altitude × alcance"
          : k === "distance"
            ? "Alcance"
            : metrics[k][0]}{" "}
        <small>
          {k === "distance" ? "m" : metrics[k][1]} ·{" "}
          {horizontal ? "alcance" : "MET"}
        </small>
      </h3>
      {!valid.length ? (
        <p>Sem amostras válidas</p>
      ) : (
        <svg viewBox="0 0 480 158">
          {[0, 1, 2, 3].map((i) => (
            <g key={i}>
              <path
                stroke="#23384e"
                strokeDasharray="4 3"
                d={"M62 " + (12 + i * 39) + "H460"}
              />
              <text x="54" textAnchor="end" y={16 + i * 39}>
                {Number(
                  (hi - (i * (hi - lo)) / 3).toPrecision(4),
                ).toLocaleString("pt-BR")}
              </text>
              <text x={62 + (i * 398) / 3} y={149} textAnchor="middle">
                {fmt(start + (i * (end - start)) / 3, 1)}
                {horizontal ? "m" : "s"}
              </text>
            </g>
          ))}
          {!horizontal && boundary != null && boundary < end && (
            <rect
              x={X(Math.max(boundary, start))}
              y={12}
              width={460 - X(Math.max(boundary, start))}
              height={117}
              fill="#ffbf6019"
            />
          )}
          {!horizontal &&
            markers
              .filter(
                (m) =>
                  m.time >= start &&
                  m.time <= end &&
                  !m.name.startsWith("Intervalo"),
              )
              .map((m, i) => (
                <line
                  key={i}
                  x1={X(m.time)}
                  x2={X(m.time)}
                  y1={12}
                  y2={129}
                  stroke="#ffbf60"
                  strokeDasharray="3 4"
                >
                  <title>
                    {m.name} · {m.time.toFixed(2)} s
                  </title>
                </line>
              ))}
          {lines.map((line, i) => {
            let last: number | null = null,
              d = "";
            const dots = [];
            for (const [x, y, u, gap, old] of line) {
              if (gap) last = null;
              if (old && [x, y, u].every(Number.isFinite)) {
                dots.push(
                  <circle
                    key={dots.length}
                    cx={X(x!)}
                    cy={Y(y!)}
                    r={1.3}
                    fill="#8595a6"
                  />,
                );
                last = null;
                continue;
              }
              if (![x, y, u].every(Number.isFinite)) {
                last = null;
                continue;
              }
              d +=
                (last === null ||
                u! <= last ||
                (i >= simulated && u! - last > 0.5)
                  ? "M"
                  : "L") +
                X(x!).toFixed(2) +
                " " +
                Y(y!).toFixed(2);
              last = u;
            }
            return (
              <g key={i}>
                {dots}
                <path
                  strokeLinecap="round"
                  d={d}
                  fill="none"
                  stroke={i ? "#ffbf60" : "#41d4e9"}
                  strokeWidth="2"
                  vectorEffect="non-scaling-stroke"
                />
              </g>
            );
          })}
          {cursor != null && cursor >= start && cursor <= end && (
            <path
              d={"M" + X(cursor) + " 12v117"}
              stroke="#d8e8ff"
              strokeDasharray="4 3"
            />
          )}
        </svg>
      )}
    </section>
  );
});

function eventTag(text: string) {
  if (/paraquedas/i.test(text)) return "Paraquedas";
  if (/pre_launch → flying/.test(text)) return "Decolagem";
  if (/→ landed|→ splashed/.test(text)) return "Pouso";
  if (/fim de empuxo/.test(text)) return "Corte";
  if (/ignição/.test(text)) return "Ignição";
  if (/estágio/.test(text)) return "Estágio";
  if (/reconexão/i.test(text)) return "Reconexão";
  if (/pausa/i.test(text)) return "Pausa";
  if (
    /sem atualização|ausentes|verificar|lacuna|erro|falha|sem conexão/i.test(
      text,
    )
  )
    return "Atenção";
  if (/ápice/.test(text)) return "Ápice";
  return "Sistema";
}

function eventLines(line: string) {
  const parts = line.match(
    /^((?:UT [\d.]+(?:\s*·\s*MET [\d.,]+)?|[\d:]+ UTC)\s*·?\s*)(.*)$/,
  );
  return (parts?.[2] || line)
    .split(" | ")
    .filter(Boolean)
    .map((text) => ({ time: parts?.[1], text, tag: eventTag(text) }));
}

export function Events({ messages }: { messages: string[] }) {
  return (
    <section className="events">
      <h3>
        <ListTree />
        Registro de eventos
      </h3>
      <div>
        {messages.some(Boolean) ? (
          messages
            .filter(Boolean)
            .slice()
            .reverse()
            .flatMap(eventLines)
            .map(({ time, text, tag }, i) => (
              <p key={i}>
                <b data-event={tag}>{tag}</b>
                <time>{time}</time>
                {text}
              </p>
            ))
        ) : (
          <p>Aguardando eventos</p>
        )}
      </div>
    </section>
  );
}

export function FlightBoard({
  row,
  history,
  events,
}: {
  row: Row;
  history: Row[];
  events: string[];
}) {
  const fuel = resources(row);
  return (
    <div className="board">
      <section className="telemetry">
        <h3>
          <Gauge />
          Instrumentos de voo
        </h3>
        <div className="values">
          {Object.keys(metrics)
            .filter((k) => !["pitch", "heading", "roll", "ut"].includes(k))
            .map((k) => (
              <Value row={row} k={k} key={k} />
            ))}
        </div>
      </section>
      <Horizon row={row} />
      <section className="resources">
        <h3>
          <BatteryMedium />
          Recursos
        </h3>
        {Object.keys(fuel).length
          ? Object.keys(fuel).map((k) => (
              <Value
                key={k}
                row={{ ...fuel, stale: row.stale, _inactive: row._inactive }}
                k={k}
              />
            ))
          : "N/D"}
        <Value row={row} k="ut" />
      </section>
      <Plot groups={[history]} k="mean_altitude" cursor={Number(row.met)} />
      <Plot groups={[history]} k="speed" cursor={Number(row.met)} />
      <Events messages={events} />
    </div>
  );
}
