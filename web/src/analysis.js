// Quantities derived only from loaded trajectories ({ t, x, y } in s and m, ring frame).
// Positions are never transformed. Radius, angle and Lz are taken about the central mass.
// No DOM access.
import {
  CENTRAL_X_M, CENTRAL_Y_M, UD_MULT, FREE_FLAG, SHOWN_FLAGS, ROW_DT_S, MAX_FREE_GAP_ROWS,
} from "./config.js";

export const RAD2DEG = 180 / Math.PI;

// Radius (about the central mass) and Lz series used by the current page.
export function analyse(traj) {
  const { t, x, y } = traj;
  const n = t.length;
  const r = new Float64Array(n);
  for (let i = 0; i < n; i++) r[i] = Math.hypot(x[i] - CENTRAL_X_M, y[i] - CENTRAL_Y_M);

  const lz = new Float64Array(n);
  for (let i = 1; i < n - 1; i++) {
    const dt = t[i + 1] - t[i - 1];
    const vx = (x[i + 1] - x[i - 1]) / dt;
    const vy = (y[i + 1] - y[i - 1]) / dt;
    lz[i] = (x[i] - CENTRAL_X_M) * vy - (y[i] - CENTRAL_Y_M) * vx;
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
  if (tt < t[0]) return { x: x[0], y: y[0], i: 0, f: 0, before: true, after: false };
  if (tt > t[n - 1]) return { x: x[n - 1], y: y[n - 1], i: n - 1, f: 0, before: false, after: true };
  if (tt === t[n - 1]) return { x: x[n - 1], y: y[n - 1], i: n - 1, f: 0, before: false, after: false };
  let lo = 0;
  let hi = n - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (t[mid] <= tt) lo = mid;
    else hi = mid;
  }
  const f = (tt - t[lo]) / (t[hi] - t[lo]);
  return { x: x[lo] + f * (x[hi] - x[lo]), y: y[lo] + f * (y[hi] - y[lo]), i: lo, f, before: false, after: false };
}

export function inRange(traj, tt) {
  return tt >= traj.t[0] && tt <= traj.t[traj.t.length - 1];
}

// Velocity from the rows around tt (one row each side). Only for the ghost figure's direction.
export function velocityAt(traj, tt) {
  const { t, x, y } = traj;
  const n = t.length;
  const i = sampleAt(traj, tt).i;
  const a = Math.max(0, i - 1);
  const b = Math.min(n - 1, i + 1);
  const dt = t[b] - t[a];
  return { vx: (x[b] - x[a]) / dt, vy: (y[b] - y[a]) / dt };
}

// Radius and angle about the central mass.
export function polar(p) {
  const dx = p.x - CENTRAL_X_M;
  const dy = p.y - CENTRAL_Y_M;
  let a = Math.atan2(dy, dx) * RAD2DEG;
  if (a < 0) a += 360;
  return { r: Math.hypot(dx, dy), angleDeg: a };
}

// ---- real-ball flags (web-viewer Requirement 14) ----

// Whether row i is drawn. Ghost rows are always drawn; track rows only with flag 1, 4, 5, 6.
export function isShown(traj, i) {
  return !traj.flag || SHOWN_FLAGS.has(traj.flag[i]);
}

const gapOk = (t, i) => t[i + 1] - t[i] <= MAX_FREE_GAP_ROWS * ROW_DT_S;

// Free-roll time: the row at tt, or both rows around tt, have flag 1 and are at most
// 1.5 row spacings apart. A trajectory without flags (a ghost) is free wherever it has data.
export function freeAt(traj, tt) {
  if (!inRange(traj, tt)) return false;
  if (!traj.flag) return true;
  const { i, f } = sampleAt(traj, tt);
  if (f === 0) return traj.flag[i] === FREE_FLAG;
  return traj.flag[i] === FREE_FLAG && traj.flag[i + 1] === FREE_FLAG && gapOk(traj.t, i);
}

// Longest run of consecutive free-roll rows, as views of the same arrays (no copy, no change).
export function freeSpan(traj) {
  if (!traj.flag) return null;
  const n = traj.t.length;
  let best = null;
  let start = -1;
  for (let i = 0; i <= n; i++) {
    const free = i < n && traj.flag[i] === FREE_FLAG;
    const joined = free && start >= 0 && gapOk(traj.t, i - 1);
    if (free && start < 0) start = i;
    else if (start >= 0 && !joined) {
      const end = i - 1;
      if (!best || end - start > best.to - best.from) best = { from: start, to: end };
      start = free ? i : -1;
    }
  }
  if (!best) return null;
  const view = (a) => (a ? a.subarray(best.from, best.to + 1) : a);
  return {
    ...best,
    frameFrom: traj.frame[best.from],
    frameTo: traj.frame[best.to],
    traj: { ...traj, t: view(traj.t), x: view(traj.x), y: view(traj.y), z: view(traj.z),
      frame: view(traj.frame), flag: view(traj.flag), uD: view(traj.uD) },
  };
}

// ---- comparison ----

// ‖a(t) − b(t)‖ in m, or null when t is outside either trajectory's time range.
export function drift(a, b, tt) {
  if (!inRange(a, tt) || !inRange(b, tt)) return null;
  const p = sampleAt(a, tt);
  const q = sampleAt(b, tt);
  return Math.hypot(p.x - q.x, p.y - q.y);
}

// Acceptable error in m: UD_MULT x u_D of the real ball at tt (linear between rows).
// null when tt is not a free-roll time or the reference has no u_D (e.g. another ghost).
export function acceptableError(real, tt) {
  if (!real.uD || !freeAt(real, tt)) return null;
  const { i, f } = sampleAt(real, tt);
  const u = f === 0 ? real.uD[i] : real.uD[i] + f * (real.uD[i + 1] - real.uD[i]);
  return Number.isFinite(u) ? (UD_MULT * u) / 1000 : null;
}

// Share (0..1) of the ghost's rows at free-roll times that are within the acceptable error.
// Only flag-1 time counts: the simulation models neither the collision nor the release.
// null when no ghost row falls in free roll.
export function syncScore(ghost, real) {
  let rows = 0;
  let ok = 0;
  for (let i = 0; i < ghost.t.length; i++) {
    const tol = acceptableError(real, ghost.t[i]);
    if (tol === null) continue;
    rows++;
    const q = sampleAt(real, ghost.t[i]);
    if (Math.hypot(ghost.x[i] - q.x, ghost.y[i] - q.y) <= tol) ok++;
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
