// Plan view of the well (web-viewer Requirement 2, 5, 6, 14). Positions are drawn as read,
// in the ring frame; the rim is centred on the origin, the central mass at its own position.
import { sampleAt, inRange, velocityAt, isShown, freeAt, acceptableError } from "./analysis.js";
import {
  R_WELL_M, R_CENTRAL_M, CENTRAL_X_M, CENTRAL_Y_M, CONTACT_STOP_M, ROW_DT_S, MAX_FREE_GAP_ROWS,
  FREE_FLAG, FLAG_LABELS, TRUTH, DRIFT,
} from "./config.js";
import { drawGhostFigure, drawSpark } from "./effects.js";

const OK = "#52E3A4";
const BAD = "#FF6B8A";
const LEFT_NOTE = "MARKERS NOT TO SCALE · RINGS: mm FROM CENTRAL MASS";
const ZOOM_NOTE_WIDEST = "ZOOMED · VIEW EDGE 0000 mm · RIM 500 mm OFF-SCREEN";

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

function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}

// Real-ball position at t, or null when the row is hidden (flag 0, 2, 3) or t lies between a
// shown and a hidden row: the real ball is never interpolated across hidden rows.
export function realPosAt(real, t) {
  const n = real.t.length;
  if (t < real.t[0]) return null;
  const s = sampleAt(real, t);
  if (s.after) return isShown(real, n - 1) ? { ...s, i: n - 1, flag: real.flag?.[n - 1] } : null;
  if (s.f === 0) return isShown(real, s.i) ? { ...s, flag: real.flag?.[s.i] } : null;
  const gapOk = real.t[s.i + 1] - real.t[s.i] <= MAX_FREE_GAP_ROWS * ROW_DT_S;
  if (!isShown(real, s.i) || !isShown(real, s.i + 1) || !gapOk) return null;
  return { ...s, flag: real.flag?.[s.i] };
}

/**
 * view: {
 *   t, zoomM, grid, paths, sparks, ghostMode, reducedMotion, playing, now,
 *   ghosts: [{ id, traj, color, visible, focus }],
 *   real: traj | null, realVisible,
 * }
 * Returns { comparison } so the page can show the same colour state as the canvas.
 */
export function drawPlan(canvas, view) {
  const { ctx, w, h } = fitCanvas(canvas);
  ctx.clearRect(0, 0, w, h);
  const k = Math.min(w, h) / 640;
  // Footnotes: one line when both fit side by side (checked against the longer, zoomed
  // right note so the layout does not jump while zooming), else two lines in a band kept
  // clear of the dial and its 270° label.
  ctx.font = `${9 * Math.max(1, k)}px ui-monospace, Consolas, monospace`;
  const lineH = 13 * Math.max(1, k);
  const notesFit =
    ctx.measureText(LEFT_NOTE).width + ctx.measureText(ZOOM_NOTE_WIDEST).width + 24 * k <= w - 28 * k;
  const foot = notesFit ? 0 : 2 * lineH;
  const half = Math.min(w, h - foot) / 2;
  const cx = w / 2;
  const cy = (h - foot) / 2;
  const sc = (half * 0.82) / view.zoomM; // px per metre
  const P = (x, y) => [cx + x * sc, cy - y * sc];

  // ---- well disc and rim ----
  const rimPx = R_WELL_M * sc;
  const dialPx = Math.min(rimPx, half - 40 * k);
  const zoomed = rimPx > dialPx + 0.5;
  const grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, dialPx);
  grad.addColorStop(0, "#241C3B");
  grad.addColorStop(0.7, "#14101F");
  grad.addColorStop(1, "#0D0B16");
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.arc(cx, cy, dialPx, 0, Math.PI * 2);
  ctx.fill();

  const [mx, my] = P(CENTRAL_X_M, CENTRAL_Y_M);
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, dialPx, 0, Math.PI * 2);
  ctx.clip();

  if (view.grid) {
    // Rings: distance from the central mass, in mm (same as the telemetry radius).
    const step = view.zoomM >= 0.3 ? 0.1 : view.zoomM > 0.12 ? 0.05 : 0.02;
    ctx.strokeStyle = "rgba(255,138,61,0.14)";
    ctx.lineWidth = 1;
    for (let a = 0; a < 180; a += 30) {
      const r = (a * Math.PI) / 180;
      const dx = Math.cos(r) * dialPx * 2;
      const dy = Math.sin(r) * dialPx * 2;
      ctx.beginPath();
      ctx.moveTo(mx - dx, my + dy);
      ctx.lineTo(mx + dx, my - dy);
      ctx.stroke();
    }
    ctx.setLineDash([2, 4]);
    ctx.strokeStyle = "rgba(255,138,61,0.22)";
    ctx.font = `${9 * Math.max(1, k)}px ui-monospace, Consolas, monospace`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let i = 1; i * step <= view.zoomM * 1.25; i++) {
      const r = i * step * sc;
      ctx.beginPath();
      ctx.arc(mx, my, r, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.setLineDash([]);
    for (let i = 1; i * step <= view.zoomM * 1.25; i++) {
      const r = i * step * sc;
      const lx = mx + r * 0.7071;
      const ly = my - r * 0.7071;
      ctx.fillStyle = "rgba(13,11,22,0.85)";
      ctx.fillRect(lx - 17, ly - 7, 34, 14);
      ctx.fillStyle = "#FFB36B";
      ctx.fillText(String(Math.round(i * step * 1000)), lx, ly);
    }
  }

  // ---- central mass (real diameter, minimum size) and contact circle ----
  const rc = Math.max(R_CENTRAL_M * sc, 6 * k);
  const cg = ctx.createRadialGradient(mx - rc * 0.3, my - rc * 0.3, 1, mx, my, rc);
  cg.addColorStop(0, "#f4f1ff");
  cg.addColorStop(1, "#8d86b3");
  ctx.fillStyle = cg;
  ctx.beginPath();
  ctx.arc(mx, my, rc, 0, Math.PI * 2);
  ctx.fill();
  if (CONTACT_STOP_M * sc > rc + 2) {
    ctx.save();
    ctx.setLineDash([2, 3]);
    ctx.strokeStyle = "rgba(216,210,232,0.45)";
    ctx.beginPath();
    ctx.arc(mx, my, CONTACT_STOP_M * sc, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
  }

  const t = view.t;
  const real = view.real && view.realVisible ? view.real : null;
  const ghosts = view.ghosts.filter((g) => g.visible);
  const focus = ghosts.find((g) => g.focus) ?? null;

  // ---- paths ----
  const strokePts = (pts, color, width, alpha, dash) => {
    if (pts.length < 2) return;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = color;
    ctx.lineWidth = width * k;
    ctx.setLineDash(dash.map((v) => v * k));
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.stroke();
    ctx.restore();
  };
  if (view.paths) {
    for (const g of ghosts) {
      const d = g.traj;
      const pts = [];
      for (let i = 0; i < d.t.length && d.t[i] <= t; i++) pts.push(P(d.x[i], d.y[i]));
      if (inRange(d, t)) {
        const s = sampleAt(d, t);
        pts.push(P(s.x, s.y));
      }
      strokePts(pts, g.color, 1.8, g.focus ? 0.55 : 0.28, [7, 4]);
    }
    if (real) {
      // Split the real path into runs of shown rows; flag 1 solid, flags 4–6 dotted.
      const d = real;
      let run = [];
      let runFree = null;
      const flush = () => {
        if (runFree) {
          ctx.save();
          ctx.shadowColor = TRUTH;
          ctx.shadowBlur = 8;
          strokePts(run, TRUTH, 1.6, 0.95, []);
          ctx.restore();
        } else strokePts(run, TRUTH, 1.4, 0.8, [1.5, 3]);
        run = [];
      };
      for (let i = 0; i < d.t.length && d.t[i] <= t; i++) {
        const shown = isShown(d, i);
        const free = d.flag?.[i] === FREE_FLAG;
        const joined = i > 0 && d.t[i] - d.t[i - 1] <= MAX_FREE_GAP_ROWS * ROW_DT_S;
        if (!shown || !joined || free !== runFree) {
          const last = run[run.length - 1];
          flush();
          // Keep the line continuous where only the style changes.
          if (shown && joined && last && runFree !== null) run.push(last);
        }
        if (shown) {
          run.push(P(d.x[i], d.y[i]));
          runFree = free;
        } else runFree = null;
      }
      const cur = realPosAt(d, t);
      if (cur && !cur.after) run.push(P(cur.x, cur.y));
      flush();
    }
  }

  // ---- wake behind the focused ghost ----
  if (focus && inRange(focus.traj, t)) {
    for (let j = 1; j <= 12; j++) {
      const tt = t - j * 0.04;
      if (tt < focus.traj.t[0]) break;
      const q = sampleAt(focus.traj, tt);
      const [x, y] = P(q.x, q.y);
      ctx.fillStyle = hexA(focus.color, 0.55 - j * 0.042);
      ctx.beginPath();
      ctx.arc(x, y, (4 - j * 0.24) * k, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // ---- comparison: focused ghost vs real ball (free roll only) or vs another ghost ----
  let comparison = null;
  const realNow = real ? realPosAt(real, t) : null;
  if (focus && inRange(focus.traj, t)) {
    const a = sampleAt(focus.traj, t);
    if (real) {
      const tol = acceptableError(real, t);
      if (tol !== null && realNow) {
        const d = Math.hypot(a.x - realNow.x, a.y - realNow.y);
        comparison = { vsReal: true, d, tol, ok: d <= tol, a, b: realNow };
      }
    } else {
      const other = ghosts.find((g) => g !== focus && inRange(g.traj, t));
      if (other) {
        const b = sampleAt(other.traj, t);
        comparison = { vsReal: false, d: Math.hypot(a.x - b.x, a.y - b.y), tol: null, ok: null, a, b, other };
      }
    }
  }
  if (comparison) {
    const [x1, y1] = P(comparison.a.x, comparison.a.y);
    const [x2, y2] = P(comparison.b.x, comparison.b.y);
    ctx.save();
    ctx.strokeStyle = DRIFT;
    ctx.lineWidth = 2 * k;
    ctx.setLineDash([3 * k, 2 * k]);
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
    ctx.restore();
    if (view.sparks && comparison.vsReal && !comparison.ok) {
      const seed = view.playing && !view.reducedMotion ? Math.floor(view.now / 60) : 7;
      const strength = Math.min(1, 0.35 + (comparison.d - comparison.tol) / 0.05);
      drawSpark(ctx, x1, y1, x2, y2, focus.color, strength, seed);
    }
  }

  // ---- real ball ----
  if (realNow) {
    const [x, y] = P(realNow.x, realNow.y);
    const core = 6 * k;
    const free = freeAt(real, t);
    ctx.save();
    ctx.globalAlpha = realNow.after ? 0.5 : 1;
    if (free) {
      // Acceptable-error circle, to scale (2·u_D; visible when zoomed in).
      const tol = acceptableError(real, t);
      if (tol !== null) {
        ctx.strokeStyle = hexA(TRUTH, 0.55);
        ctx.lineWidth = 1;
        ctx.setLineDash([2, 2]);
        ctx.beginPath();
        ctx.arc(x, y, Math.max(1, tol * sc), 0, Math.PI * 2);
        ctx.stroke();
        ctx.setLineDash([]);
      }
      const hg = ctx.createRadialGradient(x, y, core * 0.6, x, y, core * 2.6);
      hg.addColorStop(0, hexA(TRUTH, 0.35));
      hg.addColorStop(1, hexA(TRUTH, 0));
      ctx.fillStyle = hg;
      ctx.beginPath();
      ctx.arc(x, y, core * 2.6, 0, Math.PI * 2);
      ctx.fill();
      ctx.shadowColor = TRUTH;
      ctx.shadowBlur = 10;
      ctx.fillStyle = TRUTH;
      ctx.beginPath();
      ctx.arc(x, y, core, 0, Math.PI * 2);
      ctx.fill();
    } else {
      // Flags 4, 5, 6: hollow marker.
      ctx.strokeStyle = TRUTH;
      ctx.lineWidth = 2 * k;
      ctx.beginPath();
      ctx.arc(x, y, core, 0, Math.PI * 2);
      ctx.stroke();
    }
    ctx.restore();
    if (realNow.flag === 6) {
      ctx.save();
      ctx.font = `600 ${11 * Math.max(1, k)}px system-ui, sans-serif`;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = "rgba(13,11,22,0.85)";
      const label = FLAG_LABELS[6];
      const tw = ctx.measureText(label).width;
      ctx.fillRect(x + 10 * k, y - 18 * k, tw + 10, 16 * k);
      ctx.fillStyle = TRUTH;
      ctx.fillText(label, x + 15 * k, y - 10 * k);
      ctx.restore();
    }
  }

  // ---- ghost markers and the ghost figure ----
  for (const g of ghosts) {
    const s = sampleAt(g.traj, t);
    const [x, y] = P(s.x, s.y);
    const outside = s.before || s.after;
    const ring = g.focus && comparison?.vsReal ? (comparison.ok ? OK : BAD) : g.color;
    ctx.save();
    ctx.globalAlpha = outside ? 0.5 : 1;
    ctx.shadowColor = ring;
    ctx.shadowBlur = 12;
    ctx.strokeStyle = ring;
    ctx.lineWidth = (g.focus ? 2.4 : 1.8) * k;
    ctx.beginPath();
    ctx.arc(x, y, (g.focus ? 7.5 : 6) * k, 0, Math.PI * 2);
    ctx.stroke();
    ctx.restore();
    if (g.focus && view.ghostMode) {
      const v = velocityAt(g.traj, t);
      const angle = Math.atan2(-v.vy, v.vx); // canvas y points down
      const bob = view.reducedMotion ? 0 : Math.sin((view.now / 1000) * ((2 * Math.PI) / 2.6)) * 2;
      drawGhostFigure(ctx, x, y, angle, 0.9 * k, (outside ? 0.5 : 1) * 0.8, bob);
    }
  }
  ctx.restore(); // end clip

  // ---- rim, ticks, labels, brackets, footnotes (outside the clip) ----
  ctx.save();
  ctx.strokeStyle = "rgba(242,238,251,0.35)";
  ctx.lineWidth = 1.2;
  if (zoomed) ctx.setLineDash([6 * k, 5 * k]);
  ctx.beginPath();
  ctx.arc(cx, cy, dialPx, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
  ctx.font = `${10 * Math.max(1, k)}px ui-monospace, Consolas, monospace`;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (let a = 0; a < 360; a += 5) {
    const r = (a * Math.PI) / 180;
    const major = a % 30 === 0;
    const c = Math.cos(r);
    const sn = Math.sin(r);
    const r1 = dialPx + 2 * k;
    const r2 = dialPx + (major ? 14 : 7) * k;
    ctx.strokeStyle = major ? "rgba(242,238,251,0.75)" : "rgba(143,134,174,0.55)";
    ctx.lineWidth = major ? 1.4 : 1;
    ctx.beginPath();
    ctx.moveTo(cx + c * r1, cy - sn * r1);
    ctx.lineTo(cx + c * r2, cy - sn * r2);
    ctx.stroke();
    if (major) {
      ctx.fillStyle = "#8F86AE";
      ctx.fillText(`${a}°`, cx + c * (dialPx + 28 * k), cy - sn * (dialPx + 28 * k));
    }
  }
  ctx.strokeStyle = "rgba(199,125,255,0.55)";
  ctx.lineWidth = 1.2;
  const b = 20 * k;
  const o = 6 * k;
  for (const [x, y, sx, sy] of [[o, o, 1, 1], [w - o, o, -1, 1], [o, h - o, 1, -1], [w - o, h - o, -1, -1]]) {
    ctx.beginPath();
    ctx.moveTo(x, y + sy * b);
    ctx.lineTo(x, y);
    ctx.lineTo(x + sx * b, y);
    ctx.stroke();
  }
  ctx.font = `${9 * Math.max(1, k)}px ui-monospace, Consolas, monospace`;
  ctx.textBaseline = "alphabetic";
  ctx.fillStyle = "#8F86AE";
  const rightNote = zoomed
    ? `ZOOMED · VIEW EDGE ${Math.round((dialPx / sc) * 1000)} mm · RIM ${Math.round(R_WELL_M * 1000)} mm OFF-SCREEN`
    : `OUTER CIRCLE = RIM · r = ${Math.round(R_WELL_M * 1000)} mm`;
  ctx.textAlign = "left";
  ctx.fillText(LEFT_NOTE, 14 * k, h - 10 * k - (notesFit ? 0 : lineH));
  ctx.textAlign = "right";
  ctx.fillStyle = zoomed ? "#FFB36B" : "#8F86AE";
  ctx.fillText(rightNote, w - 14 * k, h - 10 * k);
  return { comparison };
}
