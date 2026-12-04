// Quantities derived only from loaded trajectories ({ t, x, y } in s and m). No DOM access.
import { TOL_FRAC, TOL_MIN_MM } from "./config.js";

export const RAD2DEG = 180 / Math.PI;

// Radius and Lz series used by the current page. Superseded by estimate.js in task 7.
export function analyse(traj) {
  const { t, x, y } = traj;
  const n = t.length;
  const r = new Float64Array(n);
  for (let i = 0; i < n; i++) r[i] = Math.hypot(x[i], y[i]);

  // Lz / m = x*vy - y*vx, central differences, ends copied from their neighbour.
  const lz = new Float64Array(n);
  for (let i = 1; i < n - 1; i++) {
    const dt = t[i + 1] - t[i - 1];
    const vx = (x[i + 1] - x[i - 1]) / dt;
    const vy = (y[i + 1] - y[i - 1]) / dt;
    lz[i] = x[i] * vy - y[i] * vx;
  }
  lz[0] = lz[1];
  lz[n - 1] = lz[n - 2];

  const lz0 = lz[0];
  const lzChangeFrac = lz0 !== 0 ? (lz[n - 1] - lz0) / Math.abs(lz0) : NaN;
  return { n, tEnd: t[n - 1], r, lz, lzChangeFrac };
}

// Linear interpolation of position at time tt. Outside the time range it returns the
// nearest row and sets `before` or `after`, so callers can draw it faded or skip it.
export function sampleAt(traj, tt) {
  const { t, x, y } = traj;
  const n = t.length;
  if (tt < t[0]) return { x: x[0], y: y[0], i: 0, before: true, after: false };
  if (tt > t[n - 1]) return { x: x[n - 1], y: y[n - 1], i: n - 1, before: false, after: true };
  if (tt === t[n - 1]) return { x: x[n - 1], y: y[n - 1], i: n - 1, before: false, after: false };
  let lo = 0;
  let hi = n - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (t[mid] <= tt) lo = mid;
    else hi = mid;
  }
  const f = (tt - t[lo]) / (t[hi] - t[lo]);
  return { x: x[lo] + f * (x[hi] - x[lo]), y: y[lo] + f * (y[hi] - y[lo]), i: lo, before: false, after: false };
}

export function inRange(traj, tt) {
  return tt >= traj.t[0] && tt <= traj.t[traj.t.length - 1];
}

// Velocity from the rows around tt (central difference over one row each side).
// Used only for the direction the ghost figure faces.
export function velocityAt(traj, tt) {
  const { t, x, y } = traj;
  const n = t.length;
  const i = sampleAt(traj, tt).i;
  const a = Math.max(0, i - 1);
  const b = Math.min(n - 1, i + 1);
  const dt = t[b] - t[a];
  return { vx: (x[b] - x[a]) / dt, vy: (y[b] - y[a]) / dt };
}

export function polar(p) {
  let a = Math.atan2(p.y, p.x) * RAD2DEG;
  if (a < 0) a += 360;
  return { r: Math.hypot(p.x, p.y), angleDeg: a };
}

// ‖a(t) − b(t)‖ in m, or null when t is outside either trajectory's time range.
export function drift(a, b, tt) {
  if (!inRange(a, tt) || !inRange(b, tt)) return null;
  const p = sampleAt(a, tt);
  const q = sampleAt(b, tt);
  return Math.hypot(p.x - q.x, p.y - q.y);
}

// Provisional viewer threshold: TOL_FRAC of the reference's radius, never below TOL_MIN_MM.
export function acceptableError(ref, tt) {
  const p = sampleAt(ref, tt);
  return Math.max(TOL_MIN_MM / 1000, TOL_FRAC * Math.hypot(p.x, p.y));
}

// Share (0..1) of the ghost's rows, inside both time ranges, whose drift from the real ball
// is within the acceptable error. null when the time ranges do not overlap.
export function syncScore(ghost, real) {
  let rows = 0;
  let ok = 0;
  for (let i = 0; i < ghost.t.length; i++) {
    const tt = ghost.t[i];
    if (!inRange(real, tt)) continue;
    rows++;
    const q = sampleAt(real, tt);
    if (Math.hypot(ghost.x[i] - q.x, ghost.y[i] - q.y) <= acceptableError(real, tt)) ok++;
  }
  return rows ? ok / rows : null;
}

// Earliest start and latest end over the given trajectories, or null when there are none.
export function tRange(trajs) {
  const list = trajs.filter(Boolean);
  if (!list.length) return null;
  return {
    start: Math.min(...list.map((tr) => tr.t[0])),
    end: Math.max(...list.map((tr) => tr.t[tr.t.length - 1])),
  };
}
