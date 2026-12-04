// Real-ball flags (web-viewer Requirement 14) on a synthetic file and on the bundled E1.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { parseTrajectoryCsv } from "../src/csv.js";
import { isShown, freeAt, freeSpan, syncScore } from "../src/analysis.js";
import { estimatePhysics } from "../src/estimate.js";

const DT = 1 / 120;

// E1-style file: flag 3 (held) → 1 → 2 (jump) → 1 → 6 (contact), z empty while held.
function e1Style() {
  const flags = [...Array(10).fill(3), ...Array(20).fill(1), 2, ...Array(30).fill(1), ...Array(8).fill(6)];
  const lines = ["frame,t_s,x_mm,y_mm,z_mm,flag,u_D_mm"];
  flags.forEach((f, k) => {
    const a = 0.5 * k * DT;
    const x = f === 3 ? -394.1 : 23.4 + 200 * Math.cos(a);
    const y = f === 3 ? 284.0 : 13.1 + 200 * Math.sin(a);
    lines.push(`${k},${(k * DT).toFixed(5)},${x},${y},${f === 3 ? "" : -20},${f},0.5`);
  });
  return parseTrajectoryCsv(lines.join("\r\n"), "E1_track.csv");
}

test("flag counts and shown rows", () => {
  const r = e1Style();
  assert.deepEqual(r.flagCounts, { 1: 50, 2: 1, 3: 10, 6: 8 });
  assert.equal(isShown(r, 0), false, "flag 3 held: not shown");
  assert.equal(isShown(r, 30), false, "flag 2 jump: not shown");
  assert.equal(isShown(r, 15), true);
  assert.equal(isShown(r, 65), true, "flag 6 shown");
});

test("free-roll times stop at the jump and at contact", () => {
  const r = e1Style();
  assert.equal(freeAt(r, r.t[15]), true);
  assert.equal(freeAt(r, r.t[30]), false, "row with flag 2");
  assert.equal(freeAt(r, (r.t[29] + r.t[30]) / 2), false, "between flag 1 and flag 2");
  assert.equal(freeAt(r, r.t[65]), false, "flag 6");
  assert.equal(freeAt(r, r.t[5]), false, "flag 3");
});

test("longest free-roll span", () => {
  const s = freeSpan(e1Style());
  assert.deepEqual([s.frameFrom, s.frameTo, s.traj.t.length], [31, 60, 30]);
});

test("flag 6 rows do not change the sync score", () => {
  const r = e1Style();
  const ghost = { kind: "ghost", t: r.t, x: Float64Array.from(r.x), y: Float64Array.from(r.y) };
  assert.equal(syncScore(ghost, r), 1);
  // Move the ghost far away during contact and hold: score must not change.
  for (let i = 0; i < r.t.length; i++) if (r.flag[i] !== 1) ghost.x[i] += 0.05;
  assert.equal(syncScore(ghost, r), 1);
});

// ---- the bundled E1 (skipped if the file is not present) ----
const E1 = fileURLToPath(new URL("../data/E1_track.csv", import.meta.url));

test("bundled E1: flags and free-roll span match the data owner's numbers", { skip: !existsSync(E1) }, () => {
  const r = parseTrajectoryCsv(readFileSync(E1, "utf8"), "E1_track.csv");
  assert.equal(r.kind, "track");
  assert.equal(r.t.length, 2112);
  assert.equal(r.skipped, 0);
  assert.equal(r.dtNote, null);
  assert.deepEqual(r.flagCounts, { 1: 927, 3: 562, 4: 455, 5: 43, 6: 125 });
  const s = freeSpan(r);
  assert.deepEqual([s.frameFrom, s.frameTo], [605, 1531]);
  const firstContact = r.frame[Array.from(r.flag).indexOf(6)];
  assert.equal(firstContact, 1532);
  // Lz over free roll only; no energy for the track file.
  const e = estimatePhysics(s.traj);
  assert.equal(e.hasEnergy, false);
  assert.ok(Number.isFinite(e.dLzPct));
});

test("bundled E1: a ghost equal to the real ball in free roll scores 100%, 10 mm off scores 0%", { skip: !existsSync(E1) }, () => {
  const r = parseTrajectoryCsv(readFileSync(E1, "utf8"), "E1_track.csv");
  const ghost = { kind: "ghost", t: r.t, x: Float64Array.from(r.x), y: Float64Array.from(r.y) };
  for (let i = 0; i < r.t.length; i++) if (r.flag[i] === 6) ghost.y[i] += 0.1; // collision not simulated
  assert.equal(syncScore(ghost, r), 1);
  const off = { ...ghost, x: Float64Array.from(r.x, (v) => v + 0.01) };
  assert.equal(syncScore(off, r), 0);
});
