// Example tests for web/src/analysis.js and web/src/estimate.js (web-viewer Req. 5–8).
import { test } from "node:test";
import assert from "node:assert/strict";
import { sampleAt, inRange, velocityAt, polar, drift, acceptableError, syncScore, tRange } from "../src/analysis.js";
import { estimatePhysics } from "../src/estimate.js";
import { CENTRAL_X_M as CX, CENTRAL_Y_M as CY } from "../src/config.js";

const DT = 1 / 120;

// Trajectory from a function of time at 120 Hz. `extra` adds track columns (flag, uD).
export function traj(n, t0, fn, extra = {}) {
  const t = new Float64Array(n), x = new Float64Array(n), y = new Float64Array(n), z = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    t[k] = t0 + k * DT;
    const p = fn(t[k], k);
    x[k] = p.x;
    y[k] = p.y;
    z[k] = p.z ?? NaN;
  }
  const out = { kind: "ghost", t, x, y, z, frame: Float64Array.from(t, (_, k) => k), hasZ: z.every(Number.isFinite) };
  if (extra.flag) {
    out.kind = "track";
    out.flag = Float64Array.from(t, (_, k) => extra.flag(k));
    out.uD = Float64Array.from(t, (_, k) => (extra.uD ? extra.uD(k) : 0.5));
  }
  return out;
}
// Circle about the central mass.
const circle = (r, w, z) => (tt) => ({ x: CX + r * Math.cos(w * tt), y: CY + r * Math.sin(w * tt), z });

test("sampleAt: exact at rows, between neighbours, flags outside the range", () => {
  const a = traj(5, 2, (tt) => ({ x: tt, y: -tt }));
  const at = sampleAt(a, a.t[2]);
  assert.equal(at.x, a.x[2]);
  assert.equal(at.i, 2);
  const mid = sampleAt(a, (a.t[1] + a.t[2]) / 2);
  assert.ok(mid.x > a.x[1] && mid.x < a.x[2]);
  assert.deepEqual([sampleAt(a, 1).before, sampleAt(a, 1).x], [true, a.x[0]]);
  assert.deepEqual([sampleAt(a, 99).after, sampleAt(a, 99).x], [true, a.x[4]]);
  const end = sampleAt(a, a.t[4]);
  assert.deepEqual([end.after, end.x], [false, a.x[4]]);
  assert.equal(inRange(a, a.t[0]), true);
  assert.equal(inRange(a, a.t[0] - 1e-9), false);
});

test("velocityAt, and polar about the central mass", () => {
  const a = traj(10, 0, (tt) => ({ x: 0.5 * tt, y: 0 }));
  assert.ok(Math.abs(velocityAt(a, 0.03).vx - 0.5) < 1e-12);
  assert.ok(Math.abs(polar({ x: CX, y: CY - 1 }).angleDeg - 270) < 1e-9);
  assert.ok(Math.abs(polar({ x: CX + 0.3, y: CY + 0.4 }).r - 0.5) < 1e-12);
  assert.ok(Math.abs(polar({ x: 0, y: 0 }).r - Math.hypot(CX, CY)) < 1e-12, "origin is not the centre");
});

test("drift: symmetric, zero for identical, null outside either range", () => {
  const a = traj(240, 0, circle(0.2, 1, 0));
  const b = traj(240, 0.5, circle(0.21, 1, 0));
  assert.equal(drift(a, a, 1), 0);
  assert.equal(drift(a, b, 1), drift(b, a, 1));
  assert.ok(Math.abs(drift(a, b, 1) - 0.01) < 1e-9);
  assert.equal(drift(a, b, 0.2), null, "before b starts");
  assert.equal(drift(a, b, 2.2), null, "after a ends");
});

test("acceptableError: 2·u_D at free-roll rows, null elsewhere and for ghosts", () => {
  const real = traj(10, 0, circle(0.2, 1, NaN), { flag: (k) => (k < 6 ? 1 : 6), uD: (k) => 0.4 + 0.1 * k });
  assert.ok(Math.abs(acceptableError(real, real.t[2]) - 2 * 0.6 / 1000) < 1e-15);
  const mid = acceptableError(real, (real.t[2] + real.t[3]) / 2);
  assert.ok(Math.abs(mid - 2 * 0.65 / 1000) < 1e-12, "linear between rows");
  assert.equal(acceptableError(real, real.t[7]), null, "flag 6 is not free roll");
  assert.equal(acceptableError(real, (real.t[5] + real.t[6]) / 2), null, "between flag 1 and flag 6");
  const ghost = traj(10, 0, circle(0.2, 1, 0));
  assert.equal(acceptableError(ghost, ghost.t[2]), null, "no u_D for a ghost");
});

test("syncScore: 1 for identical, 0 when always outside, null without overlap", () => {
  const real = traj(240, 0, circle(0.2, 1, NaN), { flag: () => 1 });
  const same = traj(240, 0, circle(0.2, 1, 0));
  assert.equal(syncScore(same, real), 1);
  const off = traj(240, 0, (tt) => ({ x: CX + 0.2 * Math.cos(tt) + 0.0011, y: CY + 0.2 * Math.sin(tt) }));
  assert.equal(syncScore(off, real), 0, "1.1 mm off with u_D 0.5 mm (2·u_D = 1 mm)");
  const later = traj(240, 10, circle(0.2, 1, 0));
  assert.equal(syncScore(later, real), null);
});

test("tRange: earliest start and latest end", () => {
  const a = traj(10, 1, circle(0.2, 1, 0));
  const b = traj(10, 3, circle(0.2, 1, 0));
  assert.deepEqual(tRange([a, null, b]), { start: 1, end: b.t[9] });
  assert.equal(tRange([]), null);
});

test("estimate: uniform circular motion about the central mass keeps E and Lz", () => {
  const e = estimatePhysics(traj(600, 0, circle(0.2, 2, -0.02)));
  assert.equal(e.hasEnergy, true);
  assert.ok(Math.abs(e.dLzPct) < 1e-6, `dLz ${e.dLzPct}`);
  assert.ok(Math.abs(e.dENetPct) < 1e-6, `dE ${e.dENetPct}`);
  assert.equal(e.energySeries.t.length, 598);
  assert.equal("pass" in e || "ok" in e || "status" in e, false, "no pass/fail field");
});

test("estimate: a track file gives Lz only, even when it has z", () => {
  const real = traj(100, 0, circle(0.2, 1, -0.03), { flag: () => 1 });
  assert.equal(real.hasZ, true);
  const e = estimatePhysics(real);
  assert.equal(e.hasEnergy, false);
  assert.equal(e.dENetPct, null);
  assert.ok(Math.abs(e.dLzPct) < 1e-6);
});

test("estimate: rising z shows an energy rise; inward spiral loses Lz", () => {
  const climb = traj(240, 0, (tt) => ({ ...circle(0.2, 1, 0)(tt), z: -0.03 + 0.01 * tt }));
  const e = estimatePhysics(climb);
  assert.ok(e.dENetPct > 0 && e.dEMaxRisePct > 0);
  const spiral = traj(240, 0, (tt) => ({ x: CX + (0.2 - 0.05 * tt) * Math.cos(tt), y: CY + (0.2 - 0.05 * tt) * Math.sin(tt), z: 0 }));
  assert.ok(estimatePhysics(spiral).dLzPct < 0);
});
