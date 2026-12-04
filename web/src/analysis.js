// Quantities derived only from the CSV (t, x, y). Nothing here is hard-coded per run.

export const RAD2DEG = 180 / Math.PI;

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
  let maxRiseFrac = 0;
  for (let i = 1; i < n; i++) {
    const rise = (Math.abs(lz[i]) - Math.abs(lz[i - 1])) / Math.abs(lz0);
    if (rise > maxRiseFrac) maxRiseFrac = rise;
  }

  let energy = null;
  if (traj.energy) {
    const e0 = traj.energy[0];
    let maxRise = 0;
    for (let i = 1; i < n; i++) maxRise = Math.max(maxRise, traj.energy[i] - traj.energy[i - 1]);
    energy = { start: e0, end: traj.energy[n - 1], change: traj.energy[n - 1] - e0, maxStepRise: maxRise };
  }

  return { n, tEnd: t[n - 1], r, lz, lzChangeFrac, maxRiseFrac, energy };
}

// Linear interpolation of position at time tt (clamped to the data range).
export function sampleAt(traj, tt) {
  const { t, x, y } = traj;
  const n = t.length;
  if (tt <= t[0]) return { x: x[0], y: y[0] };
  if (tt >= t[n - 1]) return { x: x[n - 1], y: y[n - 1] };
  let lo = 0;
  let hi = n - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (t[mid] <= tt) lo = mid;
    else hi = mid;
  }
  const f = (tt - t[lo]) / (t[hi] - t[lo]);
  return { x: x[lo] + f * (x[hi] - x[lo]), y: y[lo] + f * (y[hi] - y[lo]) };
}

export function polar(p) {
  let a = Math.atan2(p.y, p.x) * RAD2DEG;
  if (a < 0) a += 360;
  return { r: Math.hypot(p.x, p.y), angleDeg: a };
}
