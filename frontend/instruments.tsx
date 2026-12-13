import { memo } from "react";
import {
  Activity,
  Compass,
  ListTree,
  Gauge,
  BatteryMedium,
} from "lucide-react";
import { Row, numeric, reading, fmt, resources, metrics } from "./model";

export function Value({ row, k }: { row: Row; k: string }) {
  const [label, unit] = metrics[k] || [k, ""];
  const value = reading(row, k);
  return (
    <div className="value">
      <span>{label}</span>
      <strong
        className={
          value === "Inválido" ? "red" : value === "N/D" ? "muted" : ""
        }
      >
        {value} <small>{unit}</small>
      </strong>
    </div>
  );
}

export function Horizon({ row }: { row: Row }) {
  const pitch = numeric(row, "pitch"),
    roll = numeric(row, "roll");
  const old = row.version === "0.1.0";
  const ok = !old && Number.isFinite(pitch) && Number.isFinite(roll);
  return (
    <section className="attitude">
      <h3>
        <Compass />
        Atitude local
      </h3>
      <svg viewBox="-144 -138 288 276" aria-label="Horizonte artificial">
        <defs>
          <clipPath id="dial">
            <circle r="108" />
          </clipPath>
          <linearGradient id="sky" x2="0" y2="1">
            <stop stopColor="#103e79" />
            <stop offset="1" stopColor="#409bea" />
          </linearGradient>
          <linearGradient id="earth" x2="0" y2="1">
            <stop stopColor="#ac6940" />
            <stop offset="1" stopColor="#482c28" />
          </linearGradient>
        </defs>
        <circle r="126" fill="#071321" stroke="#344b64" />
        {Array.from({ length: 72 }, (_, i) => (
          <path
            key={i}
            transform={"rotate(" + i * 5 + ")"}
            d={"M0 -122v" + (i % 6 === 0 ? 11 : 5)}
            stroke={i % 6 ? "#587590" : "white"}
            strokeWidth={i % 6 ? 1 : 2}
          />
        ))}
        {ok ? (
          <g clipPath="url(#dial)">
            <g transform={`rotate(${-roll!}) translate(0 ${pitch! * 2.1})`}>
              <rect
                x="-120"
                y="-320"
                width="240"
                height="320"
                fill="url(#sky)"
              />
              <rect x="-120" width="240" height="320" fill="url(#earth)" />
              <path d="M-120 0H120" stroke="white" strokeWidth="2" />
              {Array.from({ length: 37 }, (_, i) => i - 18).map(
                (i) =>
                  i !== 0 && (
                    <g key={i} transform={"translate(0 " + -10.5 * i + ")"}>
                      <path
                        d={i % 2 ? "M-12 0H12" : "M-26 0H26"}
                        stroke="white"
                      />
                      {i % 2 === 0 && (
                        <text x="30" y="3" fill="white" fontSize="9">
                          {i * 5}
                        </text>
                      )}
                    </g>
                  ),
              )}
            </g>
          </g>
        ) : (
          <text textAnchor="middle" fill="#f7bf5b" fontSize="12">
            {old ? "Referencial legado" : "Sem atitude válida"}
          </text>
        )}
        {ok && (
          <path
            d="M-67 0H-23l7 9 M67 0H23l-7 9 M-5 0h10 M0 -108l-5 10h10Z"
            stroke="#ffd15b"
            strokeWidth="4"
            fill="none"
          />
        )}
      </svg>
      <div className="caption">
        {old
          ? "Atitude relativa ao astro"
          : Math.abs(pitch || 0) > 85
            ? "Próximo da vertical · roll incerto"
            : "Referência de superfície"}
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
}: {
  groups: Row[][];
  k: string;
  cursor?: number;
}) {
  const lines = groups.map((rows) =>
    rows.map((r) => [numeric(r, "met"), numeric(r, k), numeric(r, "ut")]),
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
        {metrics[k][0]} <small>{metrics[k][1]}</small>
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
                {fmt(start + (i * (end - start)) / 3, 1)}s
              </text>
            </g>
          ))}
          {lines.map((line, i) => {
            let last: number | null = null,
              d = "";
            for (const [x, y, u] of line) {
              if (![x, y, u].every(Number.isFinite)) {
                last = null;
                continue;
              }
              d +=
                (last === null || u! <= last || u! - last > 0.5 ? "M" : "L") +
                X(x!).toFixed(2) +
                " " +
                Y(y!).toFixed(2);
              last = u;
            }
            return (
              <path
                key={i}
                d={d}
                fill="none"
                stroke={i ? "#ffbf60" : "#41d4e9"}
                strokeWidth="2"
                vectorEffect="non-scaling-stroke"
              />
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
            .map((s, i) => <p key={i}>{s}</p>)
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
          ? Object.keys(fuel).map((k) => <Value key={k} row={fuel} k={k} />)
          : "N/D"}
        <Value row={row} k="ut" />
      </section>
      <Plot groups={[history]} k="mean_altitude" cursor={Number(row.met)} />
      <Plot groups={[history]} k="speed" cursor={Number(row.met)} />
      <Events messages={events} />
    </div>
  );
}
