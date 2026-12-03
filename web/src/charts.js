import { fitCanvas } from "./plot.js";

function niceMax(v) {
  if (!(v > 0)) return 1;
  const p = Math.pow(10, Math.floor(Math.log10(v)));
  for (const m of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) if (v <= m * p) return m * p;
  return 10 * p;
}

/**
 * series: [{ t: ArrayLike, v: ArrayLike, color, dashed?, alpha? }]
 * opts: { tMax, cursorT }
 */
export function drawLineChart(canvas, series, { tMax, cursorT, emptyText }) {
  const { ctx, w, h } = fitCanvas(canvas);
  ctx.clearRect(0, 0, w, h);
  const m = { l: 40, r: 10, t: 8, b: 22 };
  const pw = w - m.l - m.r;
  const ph = h - m.t - m.b;

  ctx.font = "11px ui-monospace, monospace";
  if (!series.length) {
    ctx.fillStyle = "rgba(210,200,255,0.6)";
    ctx.textAlign = "center";
    ctx.fillText(emptyText ?? "no data", w / 2, h / 2);
    return null;
  }

  let vMax = 0;
  for (const s of series) for (let i = 0; i < s.v.length; i++) if (s.v[i] > vMax) vMax = s.v[i];
  vMax = niceMax(vMax);
  const X = (t) => m.l + (t / tMax) * pw;
  const Y = (v) => m.t + ph - (v / vMax) * ph;

  ctx.strokeStyle = "rgba(160,140,255,0.15)";
  ctx.fillStyle = "rgba(210,200,255,0.7)";
  ctx.lineWidth = 1;
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (let i = 0; i <= 4; i++) {
    const v = (vMax * i) / 4;
    ctx.beginPath();
    ctx.moveTo(m.l, Y(v));
    ctx.lineTo(w - m.r, Y(v));
    ctx.stroke();
    ctx.fillText(String(+v.toFixed(1)), m.l - 6, Y(v));
  }
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  const tickEvery = tMax > 12 ? 4 : 2;
  for (let t = 0; t <= tMax + 1e-9; t += tickEvery) ctx.fillText(`${t}s`, X(t), h - m.b + 6);

  for (const s of series) {
    ctx.save();
    ctx.strokeStyle = s.color;
    ctx.globalAlpha = s.alpha ?? 1;
    ctx.lineWidth = 1.6;
    if (s.dashed) ctx.setLineDash([5, 4]);
    ctx.beginPath();
    for (let i = 0; i < s.t.length; i++) (i ? ctx.lineTo : ctx.moveTo).call(ctx, X(s.t[i]), Y(s.v[i]));
    ctx.stroke();
    ctx.restore();
  }

  if (cursorT != null) {
    ctx.strokeStyle = "rgba(255,255,255,0.75)";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(X(cursorT), m.t);
    ctx.lineTo(X(cursorT), m.t + ph);
    ctx.stroke();
  }
  // Map a pointer x (CSS px within canvas) back to time, for scrubbing.
  return (px) => Math.min(tMax, Math.max(0, ((px - m.l) / pw) * tMax));
}
