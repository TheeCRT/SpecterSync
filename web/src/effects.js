// Canvas effects: the ghost figure and the divergence spark. Drawn in code, no image files.

// A small ghost pointing along +x after rotation by `angle` (radians, canvas orientation):
// round head in front, wavy hem trailing behind, two eyes.
export function drawGhostFigure(ctx, x, y, angle, scale, alpha, bob = 0) {
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.translate(0, bob);
  ctx.scale(scale, scale);
  ctx.globalAlpha = alpha;
  ctx.shadowColor = "#C77DFF";
  ctx.shadowBlur = 14;
  ctx.fillStyle = "rgba(240, 232, 255, 0.92)";
  ctx.beginPath();
  ctx.arc(0, 0, 10, -Math.PI / 2, Math.PI / 2); // head, facing +x
  ctx.lineTo(-16, 10);
  // wavy hem from bottom to top, three bumps
  const hemX = -16;
  for (let k = 0; k < 3; k++) {
    const y0 = 10 - k * (20 / 3);
    const y1 = y0 - 20 / 3;
    ctx.quadraticCurveTo(hemX - 7, (y0 + y1) / 2, hemX, y1);
  }
  ctx.closePath();
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.fillStyle = "#1a1030";
  ctx.beginPath();
  ctx.arc(3.5, -3.6, 1.9, 0, Math.PI * 2);
  ctx.arc(3.5, 3.6, 1.9, 0, Math.PI * 2);
  ctx.fill();
  ctx.restore();
}

function hexA(hex, a) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${a})`;
}

// Jagged spark between two points. The same seed gives the same shape, so a paused frame is
// stable; a changing seed makes it flicker while playing.
export function drawSpark(ctx, x1, y1, x2, y2, color, strength, seed) {
  let s = seed;
  const rnd = () => {
    s = (s * 9301 + 49297) % 233280;
    return s / 233280 - 0.5;
  };
  const len = Math.hypot(x2 - x1, y2 - y1);
  const segs = Math.max(6, Math.round(len / 14));
  const nx = -(y2 - y1) / (len || 1);
  const ny = (x2 - x1) / (len || 1);
  const amp = Math.min(18, 6 + len * 0.06);
  const pts = [[x1, y1]];
  for (let i = 1; i < segs; i++) {
    const f = i / segs;
    const o = rnd() * amp * Math.sin(Math.PI * f) * 2;
    pts.push([x1 + (x2 - x1) * f + nx * o, y1 + (y2 - y1) * f + ny * o]);
  }
  pts.push([x2, y2]);
  ctx.save();
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  for (const [w, a] of [[6, 0.12 * strength], [2.4, 0.45 * strength], [1, 0.9]]) {
    ctx.strokeStyle = w === 1 ? "#F6EEFF" : hexA(color, a);
    ctx.lineWidth = w;
    ctx.shadowColor = color;
    ctx.shadowBlur = w === 6 ? 18 : 0;
    ctx.beginPath();
    pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)));
    ctx.stroke();
  }
  ctx.restore();
}
