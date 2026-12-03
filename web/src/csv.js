// Trajectory CSV reader. Columns: t, x, y (SI: s, m). Optional: KE_trans, KE_rot, PE.
// Lines starting with '#' are header/metadata (spec Requirement 4). Never writes anywhere.

const REQUIRED = ["t", "x", "y"];
const OPTIONAL_ENERGY = ["ke_trans", "ke_rot", "pe"];

export function parseTrajectoryCsv(text, label = "file") {
  const lines = text
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter((l) => l && !l.startsWith("#"));
  if (lines.length < 4) throw new Error(`${label}: needs a header and at least 3 data rows.`);

  const header = lines[0].split(",").map((h) => h.trim().toLowerCase());
  const idx = {};
  header.forEach((h, i) => (idx[h] = i));
  const missing = REQUIRED.filter((c) => !(c in idx));
  if (missing.length) throw new Error(`${label}: missing column(s) ${missing.join(", ")}. Expected t,x,y in SI units.`);

  const hasEnergy = OPTIONAL_ENERGY.every((c) => c in idx);
  const n = lines.length - 1;
  const t = new Float64Array(n);
  const x = new Float64Array(n);
  const y = new Float64Array(n);
  const energy = hasEnergy ? new Float64Array(n) : null;

  for (let i = 0; i < n; i++) {
    const cells = lines[i + 1].split(",");
    const row = (name) => Number(cells[idx[name]]);
    t[i] = row("t");
    x[i] = row("x");
    y[i] = row("y");
    if (![t[i], x[i], y[i]].every(Number.isFinite)) {
      throw new Error(`${label}: row ${i + 2} has a non-numeric t, x or y.`);
    }
    if (i > 0 && !(t[i] > t[i - 1])) throw new Error(`${label}: time must increase (row ${i + 2}).`);
    if (hasEnergy) {
      const e = row("ke_trans") + row("ke_rot") + row("pe");
      if (!Number.isFinite(e)) throw new Error(`${label}: row ${i + 2} has a non-numeric energy column.`);
      energy[i] = e;
    }
  }
  return { t, x, y, energy };
}
