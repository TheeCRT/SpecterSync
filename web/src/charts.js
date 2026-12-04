// Time-series charts (web-viewer Requirement 9). Time axis in t_s, from tMin to tMax.
// A NaN value breaks the line, so hidden or non-compared rows leave a gap.
import { fitCanvas } from "./plot.js";

// Rounds a range outward to tidy tick values.
export function niceRange(lo, hi) {
  if (!(hi > lo)) hi = lo + 1;
  const span = hi - lo;
  const base = Math.pow(10, Math.floor(Math.log10(span / 4)));
  const step = [1, 2, 2.5, 5, 10].map((f) => f * base).find((s) => span / s <= 5) ?? base * 10;
  return { lo: Math.floor(lo / step) * step, hi: Math.ceil(hi / step) * step, step };
}

/**
 * series: [{ t, v, color, dash?, width?, alpha? }]
 * refs:   [{ v, label }]  dashed amber reference lines
 * Returns a function mapping a pointer x (CSS px) to t, or null when there is nothing to draw.
 */
export function drawChart(canvas, { series, refs = [], tMin, tMax, cursorT, yMin = 0, yMaxFloor = 1, emptyText }) {
  const { ctx, w, h } = fitCanvas(canvas);
  ctx.clearRect(0, 0, w, h);
  const m = { l: 46, r: 10, t: 10, b: 22 };
  const pw = w - m.l - m.r;
  const ph = h - m.t - m.b;
  ctx.font = "11px ui-monospace, Consolas, monospace";
  if (!series.length || !(tMax > tMin)) {
    ctx.fillStyle = "rgba(210,200,255,0.6)";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(emptyText ?? "no data", w / 2, h / 2);
    return null;
  }

  let vMax = yMaxFloor;
  for (const s of series) for (let i = 0; i < s.v.length; i++) if (s.v[i] > vMax) vMax = s.v[i];
  for (const r of refs) if (r.v > vMax) vMax = r.v;
  const { lo, hi, step } = niceRange(yMin, vMax);
  const X = (t) => m.l + ((t - tMin) / (tMax - tMin)) * pw;
  const Y = (v) => m.t + ph - ((v - lo) / (hi - lo)) * ph;

  ctx.lineWidth = 1;
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let v = lo; v <= hi + step / 2; v += step) {
    ctx.strokeStyle = "rgba(160,140,255,0.13)";
    ctx.beginPath();
    ctx.moveTo(m.l, Y(v));
    ctx.lineTo(w - m.r, Y(v));
    ctx.stroke();
    ctx.fillStyle = "rgba(210,200,255,0.7)";
    ctx.fillText(String(+v.toFixed(2)), m.l - 6, Y(v));
  }
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  const span = tMax - tMin;
  const tStep = span > 12 ? 2 : span > 4 ? 1 : 0.5;
  for (let t = Math.ceil(tMin / tStep) * tStep; t <= tMax + 1e-9; t += tStep) ctx.fillText(`${+t.toFixed(1)}s`, X(t), h - m.b + 6);

  for (const r of refs) {
    if (r.v < lo || r.v > hi) continue;
    ctx.save();
    ctx.setLineDash([4, 4]);
    ctx.strokeStyle = "rgba(255,179,107,0.6)";
    ctx.beginPath();
    ctx.moveTo(m.l, Y(r.v));
    ctx.lineTo(w - m.r, Y(r.v));
    ctx.stroke();
    ctx.restore();
    ctx.fillStyle = "rgba(255,179,107,0.9)";
    ctx.textAlign = "left";
    ctx.textBaseline = "bottom";
    ctx.fillText(r.label, m.l + 4, Y(r.v) - 2);
  }

  ctx.save();
  ctx.beginPath();
  ctx.rect(m.l, m.t, pw, ph);
  ctx.clip();
  for (const s of series) {
    ctx.save();
    ctx.strokeStyle = s.color;
    ctx.globalAlpha = s.alpha ?? 1;
    ctx.lineWidth = s.width ?? 1.6;
    ctx.setLineDash(s.dash ?? []);
    ctx.beginPath();
    let pen = false;
    for (let i = 0; i < s.t.length; i++) {
      const v = s.v[i];
      if (!Number.isFinite(v)) {
        pen = false;
        continue;
      }
      if (pen) ctx.lineTo(X(s.t[i]), Y(v));
      else ctx.moveTo(X(s.t[i]), Y(v));
      pen = true;
    }
    ctx.stroke();
    ctx.restore();
  }
  ctx.restore();

  if (cursorT != null && cursorT >= tMin && cursorT <= tMax) {
    ctx.strokeStyle = "rgba(255,255,255,0.75)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(X(cursorT), m.t);
    ctx.lineTo(X(cursorT), m.t + ph);
    ctx.stroke();
  }
  return (px) => Math.min(tMax, Math.max(tMin, tMin + ((px - m.l) / pw) * (tMax - tMin)));
}
