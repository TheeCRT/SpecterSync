// Example tests for web/src/csv.js (web-viewer Requirement 3). Run: node --test web/tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { parseTrajectoryCsv, labelFromName } from "../src/csv.js";

const DT = 1 / 120;
const row = (k, t0 = 0) => (t0 + k * DT).toString();

// A ghost export: frame, t_s, x_mm, y_mm, z_mm.
function ghostCsv(n = 5, t0 = 0) {
  const lines = ["frame,t_s,x_mm,y_mm,z_mm"];
  for (let k = 0; k < n; k++) lines.push(`${100 + k},${row(k, t0)},${200 - k},${k * 1.5},${-20 + k * 0.1}`);
  return lines.join("\n");
}

// An E1-style track file: z_mm empty, flag and u_D_mm at the end.
function trackCsv(n = 5) {
  const lines = ["frame,t_s,x_mm,y_mm,z_mm,flag,u_D_mm"];
  for (let k = 0; k < n; k++) lines.push(`${k},${row(k)},${199.5 - k},${k * 1.4},,${k % 2},0.26`);
  return lines.join("\r\n");
}

test("ghost file: kind, label, values in m, t untouched", () => {
  const p = parseTrajectoryCsv(ghostCsv(5, 12.5), "runs/ghost/ghost_L2.csv");
  assert.equal(p.kind, "ghost");
  assert.equal(p.label, "L2");
  assert.equal(p.file, "ghost_L2.csv");
  assert.equal(p.t.length, 5);
  assert.equal(p.t[0], 12.5); // no time shift
  assert.equal(p.x[0], 200 / 1000);
  assert.equal(p.y[2], 3 / 1000);
  assert.equal(p.z[1], -19.9 / 1000);
  assert.equal(p.frame[0], 100);
  assert.equal(p.hasZ, true);
  assert.equal(p.skipped, 0);
  assert.equal(p.dtNote, null);
  assert.equal(p.flag, null);
});

test("E1-style track file: empty z_mm is no value, flag and u_D_mm kept", () => {
  const p = parseTrajectoryCsv(trackCsv(5), "E1_track.csv");
  assert.equal(p.kind, "track");
  assert.equal(p.label, "E1_track");
  assert.equal(p.t.length, 5, "empty z_mm must not invalidate rows");
  assert.ok(Array.from(p.z).every(Number.isNaN), "empty z_mm must be NaN, not 0");
  assert.equal(p.hasZ, false);
  assert.deepEqual(Array.from(p.flag), [0, 1, 0, 1, 0]);
  assert.equal(p.uD[3], 0.26);
  assert.equal(p.x[1], 198.5 / 1000);
});

test("columns are read by name, not by position", () => {
  const base = parseTrajectoryCsv(trackCsv(5), "E1_track.csv");
  // Same data, columns in a different order.
  const order = ["u_D_mm", "y_mm", "flag", "t_s", "z_mm", "x_mm", "frame"];
  const src = trackCsv(5).split("\r\n").map((l) => l.split(","));
  const head = src[0];
  const re = src.map((cells) => order.map((c) => cells[head.indexOf(c)]).join(","));
  const p = parseTrajectoryCsv(re.join("\n"), "E1_track.csv");
  assert.equal(p.kind, "track");
  assert.deepEqual(Array.from(p.t), Array.from(base.t));
  assert.deepEqual(Array.from(p.x), Array.from(base.x));
  assert.deepEqual(Array.from(p.y), Array.from(base.y));
  assert.deepEqual(Array.from(p.flag), Array.from(base.flag));
});

test("a missing required column is rejected with the file and column named", () => {
  const csv = ghostCsv().replace("z_mm", "depth_mm");
  assert.throws(() => parseTrajectoryCsv(csv, "ghost_v0.csv"), /ghost_v0\.csv: missing column z_mm/);
  // t is not t_s: names must match exactly.
  const csv2 = ghostCsv().replace("t_s", "t");
  assert.throws(() => parseTrajectoryCsv(csv2, "ghost_v0.csv"), /missing column t_s/);
});

test("non-increasing t_s and non-numeric positions are skipped and counted", () => {
  const lines = ghostCsv(6).split("\n");
  lines[3] = lines[2]; // duplicate time
  lines[5] = "104,0.0333,abc,1,1"; // non-numeric x
  const p = parseTrajectoryCsv(lines.join("\n"), "ghost_L1.csv");
  assert.equal(p.rows, 6);
  assert.equal(p.skipped, 2);
  assert.equal(p.t.length + p.skipped, p.rows);
});

test("100 Hz file is loaded with a spacing note", () => {
  const lines = ["frame,t_s,x_mm,y_mm,z_mm"];
  for (let k = 0; k < 5; k++) lines.push(`${k},${k * 0.01},1,2,3`);
  const p = parseTrajectoryCsv(lines.join("\n"), "ghost_v0.csv");
  assert.equal(p.t.length, 5);
  assert.match(p.dtNote, /row spacing 10\.000 ms, expected 8\.333 ms/);
});

test("comment lines, a BOM and CRLF line endings are accepted", () => {
  const csv = "\uFEFF# source: test\r\n# 120 Hz\r\n" + ghostCsv(4).replace(/\n/g, "\r\n");
  const p = parseTrajectoryCsv(csv, "ghost_L3.csv");
  assert.equal(p.kind, "ghost");
  assert.equal(p.t.length, 4);
});

test("fewer than 3 valid rows is rejected", () => {
  assert.throws(() => parseTrajectoryCsv(ghostCsv(2), "ghost_v0.csv"), /ghost_v0\.csv: need at least 3 valid rows/);
});

test("labels come from the ghost_ tag or the file name", () => {
  assert.equal(labelFromName("ghost_v0.csv"), "v0");
  assert.equal(labelFromName("C:\\data\\ghost_L1.csv"), "L1");
  assert.equal(labelFromName("my_run.csv"), "my_run");
});
