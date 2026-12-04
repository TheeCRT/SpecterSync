// Example tests for web/src/analysis.js and web/src/estimate.js (web-viewer Req. 5–8).
import { test } from "node:test";
import assert from "node:assert/strict";
import { sampleAt, inRange, velocityAt, polar, drift, acceptableError, syncScore, tRange } from "../src/analysis.js";
import { estimatePhysics } from "../src/estimate.js";

const DT = 1 / 120;

// Trajectory built from a function of time, sampled at 120 Hz from t0 for n rows.
function traj(n, t0, fn) {
  const t = new Float64Array(n), x = new Float64Array(n), y = new Float64Array(n), z = new Float64Array(n);
  for (let k = 0; k < n; k++) {
    t[k] = t0 + k * DT;
    const p = fn(t[k]);
    x[k] = p.x;
    y[k] = p.y;
    z[k] = p.z ?? NaN;
  }
  return { t, x, y, z, hasZ: z.every(Number.isFinite) };
}
const circle = (r, w, z) => (tt) => ({ x: r * Math.cos(w * tt), y: r * Math.sin(w * tt), z });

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

test("velocityAt and polar", () => {
  const a = traj(10, 0, (tt) => ({ x: 0.5 * tt, y: 0 }));
  assert.ok(Math.abs(velocityAt(a, 0.03).vx - 0.5) < 1e-12);
  assert.equal(polar({ x: 0, y: -1 }).angleDeg, 270);
  assert.equal(polar({ x: 3, y: 4 }).r, 5);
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

test("acceptableError: 10% of the reference radius, floor 2 mm", () => {
  const far = traj(10, 0, () => ({ x: 0.3, y: 0.4 }));
  assert.ok(Math.abs(acceptableError(far, 0.01) - 0.05) < 1e-12);
  const near = traj(10, 0, () => ({ x: 0.005, y: 0 }));
  assert.equal(acceptableError(near, 0.01), 0.002);
});

test("syncScore: 1 for identical, 0 when always outside, null without overlap", () => {
  const real = traj(240, 0, circle(0.2, 1, NaN));
  assert.equal(syncScore(real, real), 1);
  const off = traj(240, 0, (tt) => ({ x: 0.2 * Math.cos(tt) + 0.1, y: 0.2 * Math.sin(tt) }));
  assert.equal(syncScore(off, real), 0);
  const later = traj(240, 10, circle(0.2, 1, 0));
  assert.equal(syncScore(later, real), null);
  // Only the overlapping rows count: second half overlaps.
  const half = traj(240, 1, circle(0.2, 1, 0));
  assert.equal(syncScore(half, real), 1);
});

test("tRange: earliest start and latest end", () => {
  const a = traj(10, 1, circle(0.2, 1, 0));
  const b = traj(10, 3, circle(0.2, 1, 0));
  assert.deepEqual(tRange([a, null, b]), { start: 1, end: b.t[9] });
  assert.equal(tRange([]), null);
});

test("estimate: uniform circular motion at constant z keeps E and Lz", () => {
  const g = traj(600, 0, circle(0.2, 2, -0.02));
  const e = estimatePhysics(g);
  assert.equal(e.hasEnergy, true);
  assert.ok(Math.abs(e.dLzPct) < 1e-6, `dLz ${e.dLzPct}`);
  assert.ok(Math.abs(e.dENetPct) < 1e-6, `dE ${e.dENetPct}`);
  assert.equal(e.energySeries.t.length, 598);
  assert.equal("pass" in e || "ok" in e || "status" in e, false, "no pass/fail field");
});

test("estimate: a track file without z gives Lz only", () => {
  const real = traj(100, 0, circle(0.2, 1, NaN));
  const e = estimatePhysics(real);
  assert.equal(e.hasEnergy, false);
  assert.equal(e.dENetPct, null);
  assert.equal(e.energySeries, null);
  assert.ok(Number.isFinite(e.dLzPct));
});

test("estimate: rising z at constant speed shows an energy rise; inward spiral loses Lz", () => {
  const climb = traj(240, 0, (tt) => ({ x: 0.2 * Math.cos(tt), y: 0.2 * Math.sin(tt), z: -0.03 + 0.01 * tt }));
  const e = estimatePhysics(climb);
  assert.ok(e.dENetPct > 0 && e.dEMaxRisePct > 0);
  const spiral = traj(240, 0, (tt) => ({ x: (0.2 - 0.05 * tt) * Math.cos(tt), y: (0.2 - 0.05 * tt) * Math.sin(tt), z: 0 }));
  assert.ok(estimatePhysics(spiral).dLzPct < 0);
});
