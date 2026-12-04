// Viewer page: state, loading, telemetry, validation, charts and the render loop.
// The only module that touches the page. Arithmetic lives in the DOM-free modules.
import { parseTrajectoryCsv } from "./csv.js";
import { sampleAt, inRange, polar, freeAt, freeSpan, isShown, acceptableError, syncScore } from "./analysis.js";
import { estimatePhysics } from "./estimate.js";
import { formatStamp, fileTitle } from "./meta.js";
import { drawPlan, realPosAt } from "./plot.js";
import { drawChart } from "./charts.js";
import {
  D_WELL_MM, MAX_FILE_BYTES, GHOST_COLORS, TRUTH, DRIFT, BUNDLED_GHOST_ORDER, CONTACT_STOP_M,
  CENTRAL_X_M, CENTRAL_Y_M, FLAG_LABELS, FREE_FLAG, UD_MULT,
} from "./config.js";

const MANIFEST = "data/manifest.json";
const REDUCED_MOTION = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (id) => document.getElementById(id);
const el = Object.fromEntries(
  ["polar", "scrub", "tNow", "tEnd", "play", "reset", "showGhost", "ghostMode", "paths", "grid", "gridFlag", "sparks",
    "viewR", "viewRVal", "telT", "telR", "telA", "telNote", "telSubject", "driftLabel", "driftPct", "driftVal",
    "driftNote", "driftBox", "syncChip", "syncPct", "syncTxt", "syncBar", "eqBlock", "specList", "realStatus",
    "csvFile", "loadMsg", "chartR", "chartD", "lgR", "lgD", "driftChartTitle", "modeBanner", "authorsBtn",
    "authors", "dropHint"].map((id) => [id, $(id)]),
);

const state = {
  ghosts: [], // { id, label, file, traj, color, visible, est }
  real: null, // { file, traj, visible, span, est }
  focusId: null,
  t: 0,
  tStart: 0,
  tEnd: 1,
  speed: 1,
  playing: false,
  last: 0,
  viewR: 500,
};
const chartMap = { r: null, d: null };
let nextId = 1;

// ---------- formatting ----------
const mm = (m, d = 1) => (m * 1000).toFixed(d);
const pct = (v, d = 2) => (Number.isFinite(v) ? `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(d)} %` : "—");
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// ---------- loading ----------
function firstShownTime(traj) {
  for (let i = 0; i < traj.t.length; i++) if (isShown(traj, i)) return traj.t[i];
  return traj.t[0];
}

function recomputeRange() {
  const starts = [];
  const ends = [];
  for (const g of state.ghosts) {
    starts.push(g.traj.t[0]);
    ends.push(g.traj.t[g.traj.t.length - 1]);
  }
  if (state.real) {
    starts.push(firstShownTime(state.real.traj));
    ends.push(state.real.traj.t[state.real.traj.t.length - 1]);
  }
  if (!starts.length) {
    state.tStart = 0;
    state.tEnd = 1;
  } else {
    state.tStart = Math.min(...starts);
    state.tEnd = Math.max(...ends);
  }
  el.scrub.min = String(state.tStart);
  el.scrub.max = String(state.tEnd);
  state.t = Math.min(Math.max(state.t, state.tStart), state.tEnd);
  el.tEnd.textContent = starts.length ? `${state.tEnd.toFixed(2)} s` : "—";
}

function orderGhosts() {
  const rank = (g) => {
    const k = BUNDLED_GHOST_ORDER.indexOf(g.label);
    return k >= 0 ? k : BUNDLED_GHOST_ORDER.length + g.id;
  };
  state.ghosts.sort((a, b) => rank(a) - rank(b));
  state.ghosts.forEach((g, i) => (g.color = GHOST_COLORS[i % GHOST_COLORS.length]));
}

// info: { source, updated } from the manifest for a bundled file; empty for a file the user loads.
function addTraj(traj, info = {}) {
  const meta = { source: info.source ?? null, updated: info.updated ?? null };
  if (traj.kind === "track") {
    const span = freeSpan(traj);
    state.real = { file: traj.file, ...meta, traj, visible: true, span, est: span ? estimatePhysics(span.traj) : null };
    // With a real ball loaded, show only the focused ghost by default (Req 3.10).
    state.ghosts.forEach((g) => (g.visible = g.id === state.focusId));
    return;
  }
  const existing = state.ghosts.find((g) => g.label === traj.label);
  const g = existing ?? { id: nextId++, visible: true };
  Object.assign(g, { label: traj.label, file: traj.file, ...meta, traj, est: estimatePhysics(traj) });
  if (!existing) {
    state.ghosts.push(g);
    if (state.focusId == null) state.focusId = g.id;
    if (state.real && g.id !== state.focusId) g.visible = false;
  }
  orderGhosts();
}

function describeLoad(traj) {
  const parts = [`${traj.kind} file`, `${traj.t.length} rows`];
  if (traj.skipped) parts.push(`${traj.skipped} of ${traj.rows} rows skipped`);
  if (traj.dtNote) parts.push(traj.dtNote);
  if (traj.flagCounts) {
    parts.push("flags " + Object.entries(traj.flagCounts).map(([k, n]) => `${k}: ${n}`).join(", "));
    const s = freeSpan(traj);
    parts.push(s ? `free roll frames ${s.frameFrom}–${s.frameTo}` : "no free-roll rows");
  }
  return parts.join(" · ");
}

function addMessage(text, isError = false) {
  const li = document.createElement("li");
  li.textContent = text;
  if (isError) li.className = "err";
  el.loadMsg.append(li);
}

async function loadFiles(files) {
  for (const file of files) {
    try {
      if (file.size > MAX_FILE_BYTES) throw new Error(`${file.name}: file is larger than 20 MB.`);
      const traj = parseTrajectoryCsv(await file.text(), file.name);
      addTraj(traj);
      addMessage(`${file.name}: ${describeLoad(traj)}`);
    } catch (e) {
      addMessage(e.message, true);
    }
  }
  afterLoad();
}

function afterLoad() {
  recomputeRange();
  buildList();
  updateStatic();
  render();
}

// ---------- static panels (change only when data, focus or visibility changes) ----------
function focusGhost() {
  return state.ghosts.find((g) => g.id === state.focusId) ?? null;
}

// " · updated 4 Dec 2026, 22:17 (UTC+7)" for a bundled file with a valid time, else "".
function updatedNote(item) {
  const when = formatStamp(item.updated);
  return when ? ` · updated ${when}` : "";
}

function buildList() {
  const r = state.real;
  el.realStatus.textContent = r
    ? `${r.file} · ${r.traj.t.length} rows${r.span ? ` · free roll frames ${r.span.frameFrom}–${r.span.frameTo}` : ""}${updatedNote(r)}`
    : "waiting for track file";
  el.realStatus.title = r ? fileTitle(r.file, r.source, r.updated) : "";
  el.specList.replaceChildren();
  if (!state.ghosts.length) {
    const p = document.createElement("p");
    p.className = "fine";
    p.textContent = "No ghost file loaded yet.";
    el.specList.append(p);
  }
  for (const g of state.ghosts) {
    const row = document.createElement("div");
    row.className = "spec" + (g.id === state.focusId ? " is-focus" : "") + (g.visible ? "" : " is-off");
    row.title = fileTitle(g.file, g.source, g.updated);
    const focus = document.createElement("label");
    const radio = document.createElement("input");
    radio.type = "radio";
    radio.name = "focus";
    radio.checked = g.id === state.focusId;
    radio.setAttribute("aria-label", `Focus ghost ${g.label}`);
    radio.addEventListener("change", () => {
      state.focusId = g.id;
      g.visible = true;
      buildList();
      updateStatic();
      render();
    });
    const sw = document.createElement("span");
    sw.className = "swatch";
    sw.style.background = g.color;
    const text = document.createElement("span");
    const name = document.createElement("span");
    name.className = "name";
    name.textContent = `Ghost ${g.label}`;
    const meta = document.createElement("span");
    meta.className = "meta";
    meta.textContent = `${g.file} · ${g.traj.t.length} rows${updatedNote(g)}`;
    text.append(name, meta);
    focus.append(radio, sw, text);
    const vis = document.createElement("input");
    vis.type = "checkbox";
    vis.checked = g.visible;
    vis.setAttribute("aria-label", `Show ghost ${g.label}`);
    vis.addEventListener("change", () => {
      g.visible = vis.checked;
      buildList();
      render();
    });
    row.append(focus, document.createElement("span"), vis);
    el.specList.append(row);
  }
}

function updateStatic() {
  const r = state.real;
  const g = focusGhost();
  el.modeBanner.textContent = !r
    ? "SIMULATION ONLY · GHOSTS COMPARED WITH EACH OTHER, NOT WITH REALITY"
    : !state.ghosts.length
      ? `GROUND TRUTH · ${r.traj.label.replace(/_track$/, "")} · NO GHOST LOADED YET`
      : `GROUND TRUTH · ${r.traj.label.replace(/_track$/, "")} VS ${state.ghosts.length} GHOST${state.ghosts.length > 1 ? "S" : ""}`;
  el.modeBanner.classList.toggle("ok", !!(r && state.ghosts.length));

  // Validation score (Req 8): focused ghost vs real ball, free-roll rows only.
  let score = null;
  if (r && g) score = syncScore(g.traj, r.traj);
  if (score !== null) {
    const p = 100 * score;
    el.syncPct.textContent = `${p.toFixed(1)}%`;
    el.syncPct.className = "big-n";
    el.syncTxt.textContent = `of ghost ${g.label}'s free-roll rows within ${UD_MULT}·u_D of the real ball`;
    el.syncBar.style.width = `${p.toFixed(1)}%`;
    el.syncChip.textContent = `GHOST ${g.label}`;
  } else {
    el.syncPct.textContent = "—";
    el.syncPct.className = "big-n wait";
    el.syncTxt.textContent = !r ? "waiting for track file" : !g ? "waiting for ghost files" : "no ghost rows fall in free roll";
    el.syncBar.style.width = "0%";
    el.syncChip.textContent = "WAITING";
  }

  // Physics estimates (Req 7).
  const lines = ["Lz/m = (x − xc)·vy − (y − yc)·vx   about the central mass"];
  if (g) {
    const e = g.est;
    lines.push("", `Ghost ${g.label}`, `  ΔLz   ${pct(e.dLzPct)} of |Lz0|`);
    if (e.hasEnergy) {
      lines.push(`  ΔE    ${pct(e.dENetPct)} of K0 (net)`, `  rise  ${pct(e.dEMaxRisePct)} of K0 (largest)`);
      lines.push("  E/m = 0.7·v² + g·z");
    } else lines.push("  energy: needs z");
  } else lines.push("", "No ghost loaded.");
  if (r && r.est) {
    lines.push("", `Real ball, free roll (frames ${r.span.frameFrom}–${r.span.frameTo})`, `  ΔLz   ${pct(r.est.dLzPct)} of |Lz0|`);
    lines.push("  energy: not computed, z is computed from the fabric profile");
  }
  el.eqBlock.textContent = lines.join("\n");
}

// ---------- per-frame panels ----------
function updateTelemetry(comparison) {
  const t = state.t;
  const r = state.real;
  const g = focusGhost();
  el.tNow.textContent = `t = ${t.toFixed(2)} s`;
  el.telT.textContent = t.toFixed(2);

  // Subject: the real ball when shown at t, otherwise the focused ghost.
  const rp = r && r.visible ? realPosAt(r.traj, t) : null;
  let subj = null;
  let label = "—";
  if (rp) {
    subj = rp;
    label = `REAL BALL · ${(FLAG_LABELS[rp.flag] ?? "").toUpperCase()}`;
  } else if (g && inRange(g.traj, t)) {
    subj = sampleAt(g.traj, t);
    label = `GHOST ${g.label}`;
  }
  el.telSubject.textContent = label;
  if (subj) {
    const p = polar(subj);
    el.telR.textContent = mm(p.r, 0);
    el.telA.textContent = p.angleDeg.toFixed(1);
  } else {
    el.telR.textContent = "—";
    el.telA.textContent = "—";
  }
  el.telNote.textContent = r && !rp && t < firstShownTime(r.traj)
    ? "Real ball not shown yet (held before release)."
    : "Radius and angle about the central mass at (23.4, 13.1) mm.";

  // Drift (Req 5, 6): from the same comparison the canvas drew.
  el.driftBox.classList.remove("is-ok", "is-bad");
  if (comparison) {
    el.driftVal.textContent = mm(comparison.d, 2);
    el.driftPct.textContent = `${((comparison.d * 1000 * 100) / D_WELL_MM).toFixed(2)}% of Ø${D_WELL_MM}`;
    if (comparison.vsReal) {
      el.driftLabel.textContent = `Ghost ${g.label} vs real ball`;
      el.driftBox.classList.add(comparison.ok ? "is-ok" : "is-bad");
      el.driftNote.textContent = `${comparison.ok ? "Within" : "Beyond"} ${UD_MULT}·u_D = ${mm(comparison.tol, 2)} mm (measurement uncertainty).`;
    } else {
      const other = state.ghosts.find((x) => x.traj === comparison.other.traj);
      el.driftLabel.textContent = `Ghost ${g.label} vs ghost ${other?.label ?? ""}`;
      el.driftNote.textContent = "No real ball loaded: drift between two simulations, not against reality.";
    }
  } else {
    el.driftVal.textContent = "—";
    el.driftPct.textContent = "";
    el.driftLabel.textContent = "Ghost drift";
    el.driftNote.textContent = !g
      ? "No ghost loaded."
      : !inRange(g.traj, t)
        ? `Outside ghost ${g.label}'s time range.`
        : r
          ? "Not compared: the real ball is not rolling freely now (only flag 1 is compared)."
          : "Load a track file, or a second ghost, to see drift.";
  }
}

// ---------- charts ----------
function legend(target, items) {
  target.innerHTML = items.length
    ? items.map((it) => `<span><i style="border-top:2px ${it.dash ? "dashed" : "solid"} ${it.color}"></i>${esc(it.label)}</span>`).join("")
    : '<span class="muted">nothing to show</span>';
}

function drawCharts() {
  const tMin = state.tStart;
  const tMax = state.tEnd;
  const r = state.real;
  const g = focusGhost();
  const ghostsOn = el.showGhost.checked;
  const rad = (x, y) => Math.hypot(x - CENTRAL_X_M, y - CENTRAL_Y_M) * 1000;

  // 1) distance from the central mass
  const rs = [];
  const rl = [];
  if (r && r.visible) {
    const d = r.traj;
    const free = Float64Array.from(d.t, (_, i) => (d.flag[i] === FREE_FLAG ? rad(d.x[i], d.y[i]) : NaN));
    const other = Float64Array.from(d.t, (_, i) => (isShown(d, i) && d.flag[i] !== FREE_FLAG ? rad(d.x[i], d.y[i]) : NaN));
    rs.push({ t: d.t, v: free, color: TRUTH, width: 2 }, { t: d.t, v: other, color: TRUTH, dash: [2, 3], alpha: 0.8 });
    rl.push({ color: TRUTH, label: "Real ball, free roll" }, { color: TRUTH, dash: true, label: "Real ball, rail / contact / stopped" });
  }
  if (ghostsOn) {
    for (const gh of state.ghosts.filter((x) => x.visible)) {
      rs.push({ t: gh.traj.t, v: Float64Array.from(gh.traj.t, (_, i) => rad(gh.traj.x[i], gh.traj.y[i])), color: gh.color, dash: [6, 3], width: gh.id === state.focusId ? 2 : 1.3 });
      rl.push({ color: gh.color, dash: true, label: `Ghost ${gh.label}` });
    }
  }
  chartMap.r = drawChart(el.chartR, {
    series: rs, tMin, tMax, cursorT: state.t, yMaxFloor: 50,
    refs: [{ v: CONTACT_STOP_M * 1000, label: `contact ${mm(CONTACT_STOP_M, 1)} mm` }],
    emptyText: "no trajectory loaded",
  });
  legend(el.lgR, rl);

  // 2) drift between the focused ghost and the reference
  const ds = [];
  const dl = [];
  if (g && g.visible && ghostsOn) {
    const gt = g.traj;
    if (r && r.visible) {
      const d = Float64Array.from(gt.t, (tt, i) => {
        if (acceptableError(r.traj, tt) === null) return NaN;
        const q = sampleAt(r.traj, tt);
        return Math.hypot(gt.x[i] - q.x, gt.y[i] - q.y) * 1000;
      });
      const tol = Float64Array.from(gt.t, (tt) => {
        const e = acceptableError(r.traj, tt);
        return e === null ? NaN : e * 1000;
      });
      ds.push({ t: gt.t, v: d, color: DRIFT, width: 2 }, { t: gt.t, v: tol, color: TRUTH, dash: [4, 4], alpha: 0.8 });
      dl.push({ color: DRIFT, label: `Ghost ${g.label} vs real ball (free roll only)` }, { color: TRUTH, dash: true, label: `${UD_MULT}·u_D acceptable error` });
      el.driftChartTitle.textContent = `Drift: ghost ${g.label} vs real ball (mm)`;
    } else {
      const other = state.ghosts.find((x) => x !== g && x.visible);
      if (other) {
        const d = Float64Array.from(gt.t, (tt, i) => {
          if (!inRange(other.traj, tt)) return NaN;
          const q = sampleAt(other.traj, tt);
          return Math.hypot(gt.x[i] - q.x, gt.y[i] - q.y) * 1000;
        });
        ds.push({ t: gt.t, v: d, color: DRIFT, width: 2 });
        dl.push({ color: DRIFT, label: `Ghost ${g.label} vs ghost ${other.label}` });
      }
      el.driftChartTitle.textContent = "Drift between ghosts (mm) · real ball not loaded";
    }
  } else el.driftChartTitle.textContent = "Drift (mm)";
  chartMap.d = drawChart(el.chartD, {
    series: ds, tMin, tMax, cursorT: state.t, yMaxFloor: 5,
    emptyText: r ? "waiting for ghost files" : "needs a track file or two ghosts",
  });
  legend(el.lgD, dl);
}

// ---------- render loop ----------
function render() {
  el.scrub.value = String(state.t);
  const { comparison } = drawPlan(el.polar, {
    t: state.t, zoomM: state.viewR / 1000, grid: el.grid.checked, paths: el.paths.checked,
    sparks: el.sparks.checked, ghostMode: el.ghostMode.checked, playing: state.playing,
    now: performance.now(), reducedMotion: REDUCED_MOTION,
    ghosts: state.ghosts.map((g) => ({ ...g, visible: g.visible && el.showGhost.checked, focus: g.id === state.focusId })),
    real: state.real?.traj ?? null, realVisible: !!state.real?.visible,
  });
  updateTelemetry(comparison);
  drawCharts();
}

function setPlayLabel(kind) {
  const label = { play: "Reanimate", pause: "Pause", replay: "Replay" }[kind];
  el.play.innerHTML = `<i class="ico ico-${kind}" aria-hidden="true"></i><span>${label}</span>`;
  el.play.setAttribute("aria-label", label);
}

function tick(now) {
  if (!state.playing) return;
  state.t += Math.min(0.1, (now - state.last) / 1000) * state.speed;
  state.last = now;
  if (state.t >= state.tEnd) {
    state.t = state.tEnd;
    setPlaying(false);
  }
  render();
  if (state.playing) requestAnimationFrame(tick);
}

function setPlaying(on) {
  if (on && state.t >= state.tEnd - 1e-6) state.t = state.tStart;
  state.playing = on;
  setPlayLabel(on ? "pause" : state.t >= state.tEnd ? "replay" : "play");
  if (on) {
    state.last = performance.now();
    requestAnimationFrame(tick);
  }
}

// ---------- events ----------
el.play.addEventListener("click", () => setPlaying(!state.playing));
el.reset.addEventListener("click", () => {
  setPlaying(false);
  state.t = state.tStart;
  setPlayLabel("play");
  render();
});
el.scrub.addEventListener("input", () => {
  state.t = Number(el.scrub.value);
  if (!state.playing) setPlayLabel("play");
  render();
});
for (const btn of document.querySelectorAll(".seg-btn")) {
  btn.addEventListener("click", () => {
    state.speed = Number(btn.dataset.speed);
    document.querySelectorAll(".seg-btn").forEach((b) => {
      b.classList.toggle("is-on", b === btn);
      b.setAttribute("aria-pressed", String(b === btn));
    });
  });
}
for (const c of [el.showGhost, el.ghostMode, el.paths, el.sparks]) c.addEventListener("change", render);
el.grid.addEventListener("change", () => {
  el.gridFlag.textContent = el.grid.checked ? "CALIBRATION GRID ACTIVE" : "CALIBRATION GRID HIDDEN";
  render();
});
el.viewR.addEventListener("input", () => {
  state.viewR = Number(el.viewR.value);
  el.viewRVal.textContent = `${state.viewR} mm`;
  render();
});
el.authorsBtn.addEventListener("click", () => {
  el.authors.hidden = !el.authors.hidden;
  el.authorsBtn.setAttribute("aria-expanded", String(!el.authors.hidden));
});
el.csvFile.addEventListener("change", () => {
  const files = [...el.csvFile.files];
  el.csvFile.value = "";
  loadFiles(files);
});

// Drag and drop anywhere on the page.
let depth = 0;
window.addEventListener("dragenter", (e) => { e.preventDefault(); depth++; el.dropHint.hidden = false; });
window.addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; el.dropHint.hidden = true; } });
window.addEventListener("dragover", (e) => e.preventDefault());
window.addEventListener("drop", (e) => {
  e.preventDefault();
  depth = 0;
  el.dropHint.hidden = true;
  const files = [...e.dataTransfer.files];
  const csv = files.filter((f) => /\.csv$/i.test(f.name));
  for (const f of files) if (!csv.includes(f)) addMessage(`${f.name}: not a CSV file. Footage overlay is not available yet.`, true);
  loadFiles(csv);
});

// Space plays or pauses, except while typing or on a focused button.
window.addEventListener("keydown", (e) => {
  if (e.code !== "Space") return;
  const tg = e.target;
  if (tg.closest?.("button, select, textarea, input:not([type=range]):not([type=checkbox]):not([type=radio])")) return;
  e.preventDefault();
  setPlaying(!state.playing);
});

// Scrub by dragging on the charts.
for (const [canvas, key] of [[el.chartR, "r"], [el.chartD, "d"]]) {
  const move = (ev) => {
    const map = chartMap[key];
    if (!map) return;
    state.t = map(ev.clientX - canvas.getBoundingClientRect().left);
    render();
  };
  canvas.addEventListener("pointerdown", (ev) => { canvas.setPointerCapture(ev.pointerId); move(ev); });
  canvas.addEventListener("pointermove", (ev) => { if (canvas.hasPointerCapture(ev.pointerId)) move(ev); });
}

new ResizeObserver(() => render()).observe(el.polar);

// Decorative cobwebs.
document.querySelectorAll("svg[data-web]").forEach((svg) => {
  const S = Number(svg.dataset.web);
  const n = 7;
  const rings = Math.round(S / 43);
  const ang = (k) => (Math.PI / 2) * (k / n);
  let d = "";
  for (let k = 0; k <= n; k++) d += `M ${S} 0 L ${(S - S * Math.sin(ang(k))).toFixed(1)} ${(S * Math.cos(ang(k))).toFixed(1)} `;
  for (let j = 1; j <= rings; j++) {
    const rr = (S / rings) * j;
    for (let k = 0; k < n; k++) {
      const p = (a) => [S - rr * Math.sin(a), rr * Math.cos(a)];
      const [x1, y1] = p(ang(k));
      const [x2, y2] = p(ang(k + 1));
      const [mx, my] = p((ang(k) + ang(k + 1)) / 2);
      d += `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${(S + (mx - S) * 0.86).toFixed(1)} ${(my * 0.86).toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)} `;
    }
  }
  svg.setAttribute("viewBox", `0 0 ${S} ${S}`);
  svg.innerHTML = `<path d="${d}" stroke="#C77DFF" stroke-width="1" fill="none" stroke-linecap="round"/>`;
});

// ---------- boot ----------
(async function boot() {
  try {
    const res = await fetch(MANIFEST);
    if (!res.ok) throw new Error(`${MANIFEST}: HTTP ${res.status}`);
    const { files = [] } = await res.json();
    for (const f of files) {
      try {
        const r = await fetch(`data/${f.file}`);
        if (!r.ok) throw new Error(`data/${f.file}: HTTP ${r.status}`);
        const traj = parseTrajectoryCsv(await r.text(), f.file);
        addTraj(traj, { source: f.source, updated: f.updated });
        addMessage(`${f.file} (bundled): ${describeLoad(traj)}`);
      } catch (e) {
        addMessage(e.message, true);
      }
    }
  } catch (e) {
    addMessage(`Could not load the bundled data (${e.message}). Serve this folder over HTTP instead of opening the file directly.`, true);
  }
  // Bundled ghosts: focus the first in v0, L1, L2, L3 order; with a real ball, show only it.
  if (state.ghosts.length) {
    state.focusId = state.ghosts[0].id;
    state.ghosts.forEach((g) => (g.visible = !state.real || g.id === state.focusId));
  }
  afterLoad();
  state.t = state.tStart;
  setPlayLabel("play");
  render();
})();
