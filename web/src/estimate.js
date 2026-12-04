// Position-based physics estimates (web-viewer Requirement 7). No DOM access.
// These are estimates for a quick look, NOT the steering-tolerance checks: those run in
// verify/ on the full simulation output. The result has no pass/fail field on purpose.
import { G, ROLL_FACTOR, CENTRAL_X_M, CENTRAL_Y_M } from "./config.js";

// traj: { kind, t, x, y, z, hasZ } in s and m, ring frame.
// A track file never gets energy: its z is computed from the fabric profile, not measured.
export function estimatePhysics(traj) {
  const { t, x, y, z } = traj;
  const n = t.length;
  const useZ = traj.hasZ && traj.kind !== "track";
  const ts = [], lz = [], e = [];
  let k0 = null;
  for (let i = 1; i < n - 1; i++) {
    const dt = t[i + 1] - t[i - 1];
    const vx = (x[i + 1] - x[i - 1]) / dt;
    const vy = (y[i + 1] - y[i - 1]) / dt;
    ts.push(t[i]);
    // Lz per unit mass about the central mass.
    lz.push((x[i] - CENTRAL_X_M) * vy - (y[i] - CENTRAL_Y_M) * vx);
    if (useZ) {
      const vz = (z[i + 1] - z[i - 1]) / dt;
      const ke = ROLL_FACTOR * (vx * vx + vy * vy + vz * vz);
      if (k0 === null) k0 = ke;
      e.push(ke + G * z[i]);
    }
  }

  const last = lz.length - 1;
  const dLzPct = lz.length && lz[0] !== 0 ? (100 * (lz[last] - lz[0])) / Math.abs(lz[0]) : NaN;

  if (!useZ || !e.length || !(k0 > 0)) {
    return { hasEnergy: false, k0: null, dENetPct: null, dEMaxRisePct: null, dLzPct, energySeries: null };
  }

  // Largest rise of E above its running minimum, as a share of K0.
  let lo = e[0];
  let rise = 0;
  for (const v of e) {
    lo = Math.min(lo, v);
    rise = Math.max(rise, v - lo);
  }
  return {
    hasEnergy: true,
    k0,
    dENetPct: (100 * (e[e.length - 1] - e[0])) / k0,
    dEMaxRisePct: (100 * rise) / k0,
    dLzPct,
    energySeries: { t: Float64Array.from(ts), dEPct: Float64Array.from(e, (v) => (100 * (v - e[0])) / k0) },
  };
}
