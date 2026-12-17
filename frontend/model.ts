export type Row = Record<string, string | number | null>;
export type Flight = { rows: Row[]; stats: string; messages: string[] };
export type Entry = { id: string; name: string };
export type Catalog = {
  missions: string[];
  docs: Entry[];
  flights: (Entry & { count: number; mission: string; airborne: boolean })[];
  errors: string[];
};
export type Live = {
  safety?: import("./safety").Report;
  seq: number;
  phase?: string;
  age?: number | null;
  selection?: { mission: string; revision: string };
  row: Row | null;
  status: string;
  running: boolean;
  recording: boolean;
  events: string[];
};
export const empty: Flight = { rows: [], messages: [], stats: "" };
export async function api<T>(route: string, body?: object): Promise<T> {
  const result = await fetch(
    "/api/" + route,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-ASA": "1" },
          body: JSON.stringify(body),
        }
      : {},
  );
  const value = await result.json();
  if (!result.ok)
    throw Error(
      typeof value.detail === "string"
        ? value.detail
        : "Verifique a missão, revisão e descrição.",
    );
  return value;
}
const limits: Record<string, number[]> = {
  pitch: [-90, 90],
  roll: [-180, 180],
  heading: [0, 360],
  throttle: [0, 1],
};
export function numeric(row: Row, key: string) {
  const raw = row[key];
  if (raw == null || raw === "") return null;
  if (key === "acceleration") {
    try {
      const v = JSON.parse(String(raw));
      if (!Array.isArray(v) || v.length !== 3) return NaN;
      if (v.includes(null)) return null;
      return v.every(Number.isFinite) ? Math.hypot(...v) : NaN;
    } catch {
      return NaN;
    }
  }
  const n = Number(raw);
  if (
    !Number.isFinite(n) ||
    String(raw).trim() === "" ||
    (limits[key] && (n < limits[key][0] || n > limits[key][1]))
  )
    return NaN;
  if (
    n < 0 &&
    ["mass", "speed", "twr", "current_stage", "thrust"].includes(key)
  )
    return NaN;
  return n;
}
export function fmt(n: number, digits = 2) {
  return n.toLocaleString("pt-BR", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}
export function reading(row: Row, k: string) {
  const n = numeric(row, k);
  return n == null
    ? "N/D"
    : !Number.isFinite(n)
      ? "Inválido"
      : fmt(k === "throttle" ? n * 100 : n, k === "current_stage" ? 0 : 2);
}
export function resources(row: Row): Row {
  try {
    const map = JSON.parse(String(row.resources || "{}"));
    if (!map || Array.isArray(map) || typeof map !== "object") throw Error();
    return map;
  } catch {
    return { Recursos: "inválido" };
  }
}
export const metrics: Record<string, [string, string]> = {
  mean_altitude: ["Altitude ASL", "m"],
  surface_altitude: ["Altitude AGL", "m"],
  speed: ["Velocidade de superfície", "m/s"],
  vertical_speed: ["Velocidade vertical", "m/s"],
  horizontal_speed: ["Velocidade horizontal", "m/s"],
  acceleration: ["Aceleração", "m/s²"],
  thrust: ["Empuxo", "N"],
  available_thrust: ["Empuxo disponível", "N"],
  twr: ["TWR", ""],
  mass: ["Massa", "kg"],
  apoapsis_altitude: ["Apoastro", "m"],
  periapsis_altitude: ["Periastro", "m"],
  pitch: ["Pitch", "°"],
  heading: ["Heading", "°"],
  roll: ["Roll", "°"],
  throttle: ["Potência comandada", "%"],
  dynamic_pressure: ["Pressão dinâmica", "Pa"],
  current_stage: ["Estágio", ""],
  ut: ["Tempo universal", "s"],
};
export const plots = [
  "mean_altitude",
  "speed",
  "vertical_speed",
  "mass",
  "thrust",
  "twr",
  "pitch",
  "heading",
  "roll",
];
