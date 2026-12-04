// Trajectory CSV reader for the two layouts the viewer accepts (web-viewer Requirement 3):
//   track file: frame, t_s, x_mm, y_mm, z_mm, flag, u_D_mm   (z_mm may be empty)
//   ghost file: frame, t_s, x_mm, y_mm, z_mm
// Both at 120 Hz, mm, origin at the ring centre. Columns are found by exact name, never by
// position. The only conversion is mm -> m. No DOM access; never writes anywhere.
import { ROW_DT_S, ROW_DT_REL_TOL } from "./config.js";

export const REQUIRED_COLUMNS = ["frame", "t_s", "x_mm", "y_mm", "z_mm"];
export const TRACK_COLUMNS = ["flag", "u_D_mm"];

// Empty or missing cell -> NaN ("no value"), never 0.
function num(cell) {
  if (cell === undefined) return NaN;
  const s = cell.trim();
  return s === "" ? NaN : Number(s);
}

function median(values) {
  if (!values.length) return NaN;
  const s = [...values].sort((a, b) => a - b);
  const m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

// "path/to/ghost_L2.csv" -> "L2"; any other name -> the file name without ".csv".
export function labelFromName(name) {
  const base = String(name).split(/[\\/]/).pop();
  const m = /^ghost_(.+)\.csv$/i.exec(base);
  return m ? m[1] : base.replace(/\.csv$/i, "");
}

export function parseTrajectoryCsv(text, name = "file") {
  const lines = String(text)
    .replace(/^\uFEFF/, "")
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#"));
  if (!lines.length) throw new Error(`${name}: the file is empty.`);

  // The first non-comment line is the column row.
  const columns = lines[0].split(",").map((c) => c.trim());
  const idx = {};
  columns.forEach((c, i) => {
    if (!(c in idx)) idx[c] = i;
  });
  const missing = REQUIRED_COLUMNS.filter((c) => !(c in idx));
  if (missing.length) throw new Error(`${name}: missing column ${missing.join(", ")}.`);
  const kind = TRACK_COLUMNS.every((c) => c in idx) ? "track" : "ghost";

  const dataRows = lines.length - 1;
  const t = [], x = [], y = [], z = [], frame = [], flag = [], uD = [];
  let skipped = 0;
  for (let i = 1; i < lines.length; i++) {
    const cells = lines[i].split(",");
    const cell = (col) => (col in idx ? cells[idx[col]] : undefined);
    const ts = num(cell("t_s"));
    const xm = num(cell("x_mm"));
    const ym = num(cell("y_mm"));
    if (![ts, xm, ym].every(Number.isFinite) || (t.length && !(ts > t[t.length - 1]))) {
      skipped++;
      continue;
    }
    t.push(ts);
    x.push(xm / 1000);
    y.push(ym / 1000);
    z.push(num(cell("z_mm")) / 1000);
    frame.push(num(cell("frame")));
    if (kind === "track") {
      flag.push(num(cell("flag")));
      uD.push(num(cell("u_D_mm")));
    }
  }
  if (t.length < 3) throw new Error(`${name}: need at least 3 valid rows (found ${t.length}).`);

  // Track files: rows per flag value (empty flag counted as "empty").
  let flagCounts = null;
  if (kind === "track") {
    flagCounts = {};
    for (const f of flag) {
      const k = Number.isFinite(f) ? String(f) : "empty";
      flagCounts[k] = (flagCounts[k] ?? 0) + 1;
    }
  }

  const dts = [];
  for (let i = 1; i < t.length; i++) dts.push(t[i] - t[i - 1]);
  const dt = median(dts);
  const dtNote =
    Math.abs(dt - ROW_DT_S) / ROW_DT_S > ROW_DT_REL_TOL
      ? `row spacing ${(dt * 1000).toFixed(3)} ms, expected ${(ROW_DT_S * 1000).toFixed(3)} ms (120 Hz)`
      : null;

  const f64 = (a) => Float64Array.from(a);
  return {
    kind,
    label: labelFromName(name),
    file: String(name).split(/[\\/]/).pop(),
    t: f64(t),
    x: f64(x),
    y: f64(y),
    z: f64(z),
    frame: f64(frame),
    flag: kind === "track" ? f64(flag) : null,
    uD: kind === "track" ? f64(uD) : null,
    flagCounts,
    hasZ: z.every(Number.isFinite),
    rows: dataRows,
    skipped,
    dtNote,
  };
}
