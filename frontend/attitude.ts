import { numeric, type Row } from "./model";

type Vector = [number, number, number];
const rad = Math.PI / 180;
const dot = (a: Vector, b: Vector) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
function cross(a: Vector, b: Vector): Vector {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}
function unit(v: Vector): Vector {
  const length = Math.hypot(...v);
  return v.map((x) => x / length) as Vector;
}
function decode(value: Row[string]): Vector | null {
  try {
    const a = JSON.parse(String(value));
    return Array.isArray(a) &&
      a.length === 3 &&
      a.every(Number.isFinite) &&
      Math.abs(Math.hypot(...a) - 1) < 0.05
      ? unit(a as Vector)
      : null;
  } catch {
    return null;
  }
}

// Basis in the local (zenith, north, east) frame.
export function direction(pitch: number, heading: number): Vector {
  const p = pitch * rad,
    h = heading * rad;
  return [Math.sin(p), Math.cos(p) * Math.cos(h), Math.cos(p) * Math.sin(h)];
}

export function attitude(row: Row) {
  if (row.version === "0.1.0") return null;
  const delayed = String(row.stale || "").split("|");
  let f = decode(row.forward_local),
    r = decode(row.right_local);
  const estimated =
    delayed.some((k) => ["forward_local", "right_local"].includes(k)) ||
    !f ||
    !r ||
    Math.abs(dot(f, r)) > 0.08;
  if (estimated || !f || !r) {
    if (delayed.some((k) => ["pitch", "heading", "roll"].includes(k)))
      return null;
    const [p, h, b] = ["pitch", "heading", "roll"].map((k) => numeric(row, k));
    if (![p, h, b].every(Number.isFinite)) return null;
    f = direction(p!, h!);
    const level = direction(0, h! + 90),
      up = cross(f, level);
    r = level.map(
      (x, i) => x * Math.cos(b! * rad) - up[i] * Math.sin(b! * rad),
    ) as Vector;
  }
  const up = unit(cross(f, r)),
    right = cross(up, f),
    forward = f;
  const tilt = Math.atan2(right[0], up[0]) / rad;
  const pitch = Math.asin(Math.max(-1, Math.min(1, forward[0]))) / rad;
  function project(lat: number, lon: number) {
    const d = direction(lat, lon);
    return { x: 108 * dot(right, d), y: -108 * dot(up, d), z: dot(forward, d) };
  }
  return { estimated, tilt, pitch, project };
}

type Basis = NonNullable<ReturnType<typeof attitude>>;
export function gridPath(basis: Basis, angle: number, meridian: boolean) {
  let visible = false,
    d = "";
  for (let t = meridian ? -90 : 0; t <= (meridian ? 90 : 360); t += 3) {
    const { x, y, z } = meridian
      ? basis.project(t, angle)
      : basis.project(angle, t);
    if (z >= -1e-8)
      d += (visible ? "L" : "M") + x.toFixed(2) + " " + y.toFixed(2);
    visible = z >= -1e-8;
  }
  return d;
}

export function horizonPath(pitch: number) {
  let path = "";
  for (let i = 0; i <= 60; i++) {
    const a = (i * Math.PI) / 60;
    path +=
      (i ? "L" : "M") +
      (-108 * Math.cos(a)).toFixed(2) +
      " " +
      (108 * Math.sin(pitch * rad) * Math.sin(a)).toFixed(2);
  }
  return path;
}
