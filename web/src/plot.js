import { sampleAt } from "./analysis.js";

export const WELL_RADIUS_MM = 500; // clamp radius R, product.md (inner ring Ø 1,000 mm)
export const CENTRAL_MASS_D_MM = 36.512; // product.md

// Size a canvas to its CSS box at device pixel ratio. Returns the CSS-pixel size.
export function fitCanvas(canvas) {
  const dpr = window.devicePixelRatio || 1;
  const rect = canvas.getBoundingClientRect();
  const w = Math.max(1, Math.round(rect.width));
  const h = Math.max(1, Math.round(rect.height));
  if (canvas.width !== w * dpr || canvas.height !== h * dpr) {
    canvas.width = w * dpr;
    canvas.height = h * dpr;
  }
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  return { ctx, w, h };
}

function ringStep(viewR) {
  const steps = [10, 25, 50, 100, 125, 250];
  return steps.find((s) => viewR / s <= 6) ?? 250;
}

/**
 * state: {
 *   viewR (mm), grid, paths, ghostMode, t,
 *   specimens: [{ traj, color, visible, focus, label }],
 *   real: traj | null, drift: [{ a: {x,y}, b: {x,y} }] (metres)
 * }
 */
export function drawPolar(canvas, state) {
  const { ctx, w, h } = fitCanvas(canvas);
  ctx.clearRect(0, 0, w, h);

  const pad = 26;
  const cx = w / 2;
  const cy = h / 2;
  const R = Math.min(w, h) / 2 - pad;
  const pxPerMm = R / state.viewR;
  const toPx = (p) => ({ x: cx + p.x * 1000 * pxPerMm, y: cy - p.y * 1000 * pxPerMm });

  if (state.grid) {
    ctx.save();
    ctx.lineWidth = 1;
    ctx.strokeStyle = "rgba(160,140,255,0.18)";
    ctx.fillStyle = "rgba(210,200,255,0.55)";
    ctx.font = "11px ui-monospace, monospace";
    const step = ringStep(state.viewR);
    for (let rr = step; rr <= state.viewR + 1e-6; rr += step) {
      ctx.beginPath();
      ctx.arc(cx, cy, rr * pxPerMm, 0, Math.PI * 2);
      ctx.stroke();
      // Labels sit at 75°, between the 60° and 90° spokes, so they never collide with angle labels.
      const la = (75 * Math.PI) / 180;
      ctx.fillText(String(rr), cx + rr * pxPerMm * Math.cos(la) + 3, cy - rr * pxPerMm * Math.sin(la) + 12);
    }
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let a = 0; a < 360; a += 30) {
      const rad = (a * Math.PI) / 180;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.lineTo(cx + R * Math.cos(rad), cy - R * Math.sin(rad));
      ctx.setLineDash([2, 5]);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillText(`${a}°`, cx + (R + 15) * Math.cos(rad), cy - (R + 15) * Math.sin(rad));
    }
    ctx.restore();
  }

  // Everything inside the view circle is clipped to it.
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.clip();

  // Central mass, to scale (floor of 4 px so it stays visible when zoomed out).
  const massR = Math.max(4, (CENTRAL_MASS_D_MM / 2) * pxPerMm);
  const g = ctx.createRadialGradient(cx - massR * 0.3, cy - massR * 0.3, 1, cx, cy, massR);
  g.addColorStop(0, "#f4f1ff");
  g.addColorStop(1, "#8d86b3");
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, massR, 0, Math.PI * 2);
  ctx.fill();

  const upTo = (traj, tt) => {
    const pts = [];
    for (let i = 0; i < traj.t.length && traj.t[i] <= tt; i++) pts.push(toPx({ x: traj.x[i], y: traj.y[i] }));
    pts.push(toPx(sampleAt(traj, tt)));
    return pts;
  };

  const strokePath = (pts, color, width, alpha) => {
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.lineJoin = "round";
    ctx.beginPath();
    pts.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
    ctx.stroke();
    ctx.restore();
  };

  const marker = (p, color, ghost, focus) => {
    ctx.save();
    ctx.shadowColor = color;
    ctx.shadowBlur = ghost ? 16 : focus ? 10 : 4;
    ctx.fillStyle = ghost ? color + "99" : color;
    ctx.strokeStyle = color;
    ctx.lineWidth = ghost ? 1.5 : 1;
    ctx.beginPath();
    ctx.arc(p.x, p.y, focus ? 6 : 5, 0, Math.PI * 2);
    ctx.fill();
    if (ghost) ctx.stroke();
    ctx.restore();
  };

  for (const s of state.specimens) {
    if (!s.visible) continue;
    if (state.paths) strokePath(upTo(s.traj, state.t), s.color, s.focus ? 1.8 : 1.2, s.focus ? 0.9 : 0.55);
  }
  if (state.real && state.paths) strokePath(upTo(state.real, state.t), "#2fe6c8", 2, 0.95);

  // Drift vectors (dashed orange).
  ctx.save();
  ctx.strokeStyle = "#ffa13d";
  ctx.lineWidth = 1.5;
  ctx.setLineDash([4, 4]);
  for (const d of state.drift) {
    const a = toPx(d.a);
    const b = toPx(d.b);
    ctx.beginPath();
    ctx.moveTo(a.x, a.y);
    ctx.lineTo(b.x, b.y);
    ctx.stroke();
  }
  ctx.restore();

  for (const s of state.specimens) {
    if (s.visible) marker(toPx(sampleAt(s.traj, state.t)), s.color, state.ghostMode, s.focus);
  }
  if (state.real) marker(toPx(sampleAt(state.real, state.t)), "#2fe6c8", false, true);

  ctx.restore();

  // Outer rim.
  ctx.strokeStyle = "rgba(190,175,255,0.35)";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.stroke();
}
