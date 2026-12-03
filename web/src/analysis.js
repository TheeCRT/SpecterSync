// Quantities derived only from the CSV (t, x, y). Nothing here is hard-coded per run.

export const RAD2DEG = 180 / Math.PI;

// Viewer threshold for the Lz checks. The BOT-01 CSVs are rounded to 6 decimals, so this is
// NOT the spec tolerance TOL_L (1e-5), which applies to simulation output at full precision.
export const LZ_VIEW_TOL = 1e-2;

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

// Claim checks. `claim` comes from a declared claim with a cited source (see main.js).
// Returns { status: "pass" | "fail" | "na", lines: [...] }.
export function checkClaim(claim, a) {
  const pct = (v) => `${(v * 100).toFixed(2)}%`;
  const lines = [];
  lines.push(`Lz (per unit mass) change: ${pct(a.lzChangeFrac)}`);
  lines.push(`Largest single-step rise of |Lz|: ${pct(a.maxRiseFrac)} of |Lz₀| (limit ${pct(LZ_VIEW_TOL)})`);

  if (a.energy) {
    lines.push(`Max single-step energy rise: ${a.energy.maxStepRise.toExponential(2)} J`);
  } else {
    lines.push("Energy: not computed. This CSV has only t, x, y; energy needs z(r), mass and the KE/PE columns.");
  }

  if (!claim) return { status: "na", lines };

  let ok;
  if (claim.expect === "lz_non_increasing") ok = a.maxRiseFrac <= LZ_VIEW_TOL;
  else if (claim.expect === "lz_conserved") ok = Math.abs(a.lzChangeFrac) <= LZ_VIEW_TOL;
  else return { status: "na", lines };
  return { status: ok ? "pass" : "fail", lines };
}
