import { parseTrajectoryCsv } from "./csv.js";
import { analyse, sampleAt, polar, checkClaim } from "./analysis.js";
import { drawPolar } from "./plot.js";
import { drawLineChart } from "./charts.js";

const WELL_DIAMETER_MM = 1000; // product.md
const MAX_FILE_BYTES = 20 * 1024 * 1024;
const PALETTE = ["#a56bff", "#6b9bff", "#ff7bd5", "#f2d45c", "#7be0ff"];

// Preloaded specimens: BOT-01 runs (frozen). Claims are quoted from the run's own code or
// the BOT-01 results file, never invented here.
const PRELOADED = [
  {
    label: "Specimen A",
    run: "K-B-02",
    file: "data/specimen_a_K-B-02.csv",
    claim: {
      text: "rolling resistance is on (mu_roll = 0.002), so |Lz| should never increase.",
      source: "K-B-02_sim.py, mu_roll",
      expect: "lz_non_increasing",
    },
    verdict: "Fails: membrane mass declared but not used; two sign errors cancel out.",
  },
  {
    label: "Specimen B",
    run: "G-B-01",
    file: "data/specimen_b_G-B-01.csv",
    claim: {
      text: "friction is declared zero, so Lz should stay constant.",
      source: "BOT-01_blind_results.md, G-B-01 row",
      expect: "lz_conserved",
    },
    verdict: "Fails B3 only: friction declared zero.",
  },
];

const $ = (id) => document.getElementById(id);
const el = {
  polar: $("polar"), scrub: $("scrub"), tNow: $("tNow"), tEnd: $("tEnd"),
  play: $("play"), reset: $("reset"), showGhost: $("showGhost"), ghostMode: $("ghostMode"),
  paths: $("paths"), grid: $("grid"), gridFlag: $("gridFlag"), viewR: $("viewR"), viewRVal: $("viewRVal"),
  telT: $("telT"), telR: $("telR"), telA: $("telA"), telNote: $("telNote"),
  driftLabel: $("driftLabel"), driftPct: $("driftPct"), driftVal: $("driftVal"), driftChartTitle: $("driftChartTitle"),
  verifyChip: $("verifyChip"), claimText: $("claimText"), verdictText: $("verdictText"), eqBlock: $("eqBlock"), checkLines: $("checkLines"),
  specList: $("specList"), realRow: $("realRow"), realStatus: $("realStatus"),
  gtFile: $("gtFile"), ghostFile: $("ghostFile"), fileError: $("fileError"),
  chartR: $("chartR"), chartD: $("chartD"), modeBanner: $("modeBanner"),
  authorsBtn: $("authorsBtn"), authors: $("authors"),
};

const state = {
  specimens: [], // { id, label, run, traj, a, color, visible, claim }
  real: null,
  realName: "",
  focusId: null,
  t: 0,
  tEnd: 10,
  speed: 1,
  playing: false,
  last: 0,
  viewR: 250,
};
let chartMappers = { r: null, d: null };
let nextId = 1;

function showError(msg) {
  el.fileError.textContent = msg;
  el.fileError.hidden = !msg;
}

function recomputeEnd() {
  const ends = state.specimens.map((s) => s.traj.t[s.traj.t.length - 1]);
  if (state.real) ends.push(state.real.t[state.real.t.length - 1]);
  state.tEnd = ends.length ? Math.max(...ends) : 10;
  el.scrub.max = String(state.tEnd);
  el.tEnd.textContent = `${state.tEnd.toFixed(2)} s`;
  state.t = Math.min(state.t, state.tEnd);
}

function addSpecimen({ label, run, traj, claim, verdict }) {
  const id = nextId++;
  state.specimens.push({
    id, label, run, traj, a: analyse(traj),
    color: PALETTE[(id - 1) % PALETTE.length], visible: true, claim: claim ?? null, verdict: verdict ?? null,
  });
  if (state.focusId == null) state.focusId = id;
  recomputeEnd();
  buildSpecList();
}

function buildSpecList() {
  el.specList.replaceChildren();
  for (const s of state.specimens) {
    const row = document.createElement("div");
    row.className = "spec" + (s.id === state.focusId ? " is-focus" : "");

    const focus = document.createElement("label");
    const radio = document.createElement("input");
    radio.type = "radio"; radio.name = "focus"; radio.checked = s.id === state.focusId;
    radio.addEventListener("change", () => { state.focusId = s.id; buildSpecList(); render(); });
    const sw = document.createElement("span");
    sw.className = "swatch"; sw.style.background = s.color;
    const text = document.createElement("span");
    const name = document.createElement("span");
    name.className = "name"; name.textContent = s.label;
    const meta = document.createElement("span");
    meta.className = "meta"; meta.textContent = s.run;
    text.append(name, meta);
    focus.append(radio, sw, text);

    const spacer = document.createElement("span");
    const vis = document.createElement("input");
    vis.type = "checkbox"; vis.checked = s.visible;
    vis.setAttribute("aria-label", `Show ${s.label}`);
    vis.addEventListener("change", () => { s.visible = vis.checked; render(); });

    row.append(focus, spacer, vis);
    el.specList.append(row);
  }
}

function focusSpecimen() {
  return state.specimens.find((s) => s.id === state.focusId) ?? null;
}

// Which two things the drift vector compares.
function driftPair() {
  const f = focusSpecimen();
  const visible = state.specimens.filter((s) => s.visible);
  if (state.real && f && f.visible) return { a: f, b: { traj: state.real, label: "real ball" }, vsReal: true };
  if (visible.length >= 2) {
    const first = visible.find((s) => s.id === state.focusId) ?? visible[0];
    const other = visible.find((s) => s !== first);
    return { a: first, b: other, vsReal: false };
  }
  return null;
}

const dist = (p, q) => Math.hypot(p.x - q.x, p.y - q.y);

function render() {
  const t = state.t;
  const showGhost = el.showGhost.checked;
  const f = focusSpecimen();
  const pair = showGhost ? driftPair() : null;

  drawPolar(el.polar, {
    viewR: state.viewR, grid: el.grid.checked, paths: el.paths.checked,
    ghostMode: el.ghostMode.checked, t,
    specimens: state.specimens.map((s) => ({ ...s, visible: s.visible && showGhost, focus: s.id === state.focusId })),
    real: state.real,
    drift: pair ? [{ a: sampleAt(pair.a.traj, t), b: sampleAt(pair.b.traj, t) }] : [],
  });

  el.scrub.value = String(t);
  el.tNow.textContent = `t = ${t.toFixed(2)} s`;
  el.telT.textContent = t.toFixed(2);

  if (f) {
    const p = polar(sampleAt(f.traj, t));
    el.telR.textContent = (p.r * 1000).toFixed(0);
    el.telA.textContent = p.angleDeg.toFixed(1);
  }

  if (pair) {
    const d = dist(sampleAt(pair.a.traj, t), sampleAt(pair.b.traj, t)) * 1000;
    el.driftVal.textContent = d.toFixed(2);
    el.driftPct.textContent = `${((d / WELL_DIAMETER_MM) * 100).toFixed(2)}% of Ø${WELL_DIAMETER_MM}`;
    el.driftLabel.textContent = pair.vsReal ? `${pair.a.label} drift vs real ball` : `Ghost drift: ${pair.a.label} vs ${pair.b.label}`;
    el.telNote.textContent = pair.vsReal
      ? `Radius and angle: ${f.label}.`
      : `Radius and angle: ${f?.label}. No ground truth yet, so drift is measured between two ghosts, not against reality.`;
  } else {
    el.driftVal.textContent = "n/a";
    el.driftPct.textContent = "";
    el.driftLabel.textContent = "Ghost drift";
    el.telNote.textContent = "Show at least two ghosts, or load a ground truth CSV, to see drift.";
  }

  renderCharts(pair);
  renderVerify(f);
}

function renderCharts(pair) {
  const showGhost = el.showGhost.checked;
  const rSeries = [];
  for (const s of state.specimens) {
    if (!s.visible || !showGhost) continue;
    rSeries.push({ t: s.traj.t, v: Array.from(s.a.r, (m) => m * 1000), color: s.color, alpha: s.id === state.focusId ? 1 : 0.7, dashed: s.id !== state.focusId });
  }
  if (state.real) {
    const ra = analyse(state.real);
    rSeries.push({ t: state.real.t, v: Array.from(ra.r, (m) => m * 1000), color: "#2fe6c8" });
  }
  chartMappers.r = drawLineChart(el.chartR, rSeries, { tMax: state.tEnd, cursorT: state.t, emptyText: "no visible specimen" });

  const dSeries = [];
  if (pair) {
    const n = 400;
    const ts = new Float64Array(n);
    const vs = new Float64Array(n);
    for (let i = 0; i < n; i++) {
      ts[i] = (state.tEnd * i) / (n - 1);
      vs[i] = dist(sampleAt(pair.a.traj, ts[i]), sampleAt(pair.b.traj, ts[i])) * 1000;
    }
    dSeries.push({ t: ts, v: vs, color: "#ffa13d" });
  }
  el.driftChartTitle.textContent = pair
    ? pair.vsReal ? `Drift between ${pair.a.label} and the real ball (mm)` : `Drift between ${pair.a.label} and ${pair.b.label} (mm). Real ball not loaded`
    : "Drift (mm)";
  chartMappers.d = drawLineChart(el.chartD, dSeries, { tMax: state.tEnd, cursorT: state.t, emptyText: "needs two ghosts or a ground truth CSV" });
}

const fmt = (v, d = 3) => (Number.isFinite(v) ? v.toExponential(d) : "n/a");

function renderVerify(f) {
  if (!f) {
    el.verifyChip.textContent = "N/A";
    el.verifyChip.className = "chip";
    el.claimText.textContent = "";
    el.eqBlock.textContent = "";
    el.checkLines.replaceChildren();
    return;
  }
  const res = checkClaim(f.claim, f.a);
  const n = f.a.n;
  el.verifyChip.textContent = { pass: "CLAIM HOLDS · Lz", fail: "CLAIM CONTRADICTED · Lz", na: "NO CLAIM TO CHECK" }[res.status];
  el.verifyChip.className = "chip " + (res.status === "na" ? "" : res.status);

  el.claimText.textContent = f.claim
    ? `${f.label} (${f.run}) declares: ${f.claim.text} Source: ${f.claim.source}.`
    : `${f.label} (${f.run}): no declared claim is attached to this file, so nothing is judged. The numbers below are measurements only.`;
  el.verdictText.hidden = !f.verdict;
  el.verdictText.textContent = f.verdict ? `BOT-01 review verdict for ${f.run}: ${f.verdict} This panel checks only one claim.` : "";

  const lines = [
    "Lz / m = x·vy − y·vx",
    `start  ${fmt(f.a.lz[0])} m²/s`,
    `end    ${fmt(f.a.lz[n - 1])} m²/s`,
    `change ${(f.a.lzChangeFrac * 100).toFixed(2)} %`,
  ];
  if (f.a.energy) {
    lines.push("", "E = KE_trans + KE_rot + PE", `max step rise ${fmt(f.a.energy.maxStepRise)} J`);
  }
  el.eqBlock.textContent = lines.join("\n");

  el.checkLines.replaceChildren(
    ...res.lines.map((text) => {
      const li = document.createElement("li");
      li.textContent = text;
      return li;
    }),
  );
}

// Icons are drawn with CSS, so they do not depend on the font having ▶ or ❚❚.
function setPlayLabel(kind) {
  const label = { play: "Reanimate", pause: "Pause", replay: "Replay" }[kind];
  el.play.innerHTML = `<i class="ico ico-${kind}" aria-hidden="true"></i><span>${label}</span>`;
}

// ---- animation ----
function tick(now) {
  if (!state.playing) return;
  const dt = (now - state.last) / 1000;
  state.last = now;
  state.t += dt * state.speed;
  if (state.t >= state.tEnd) {
    state.t = state.tEnd;
    setPlaying(false);
  }
  render();
  if (state.playing) requestAnimationFrame(tick);
}

function setPlaying(on) {
  state.playing = on;
  setPlayLabel(on ? "pause" : state.t >= state.tEnd ? "replay" : "play");
  if (on) {
    if (state.t >= state.tEnd) state.t = 0;
    state.last = performance.now();
    requestAnimationFrame(tick);
  }
}

// ---- events ----
el.play.addEventListener("click", () => setPlaying(!state.playing));
el.reset.addEventListener("click", () => { setPlaying(false); state.t = 0; setPlayLabel("play"); render(); });
el.scrub.addEventListener("input", () => { state.t = Number(el.scrub.value); if (!state.playing) setPlayLabel("play"); render(); });
for (const btn of document.querySelectorAll(".seg-btn")) {
  btn.addEventListener("click", () => {
    state.speed = Number(btn.dataset.speed);
    document.querySelectorAll(".seg-btn").forEach((b) => b.classList.toggle("is-on", b === btn));
  });
}
for (const c of [el.showGhost, el.ghostMode, el.paths]) c.addEventListener("change", render);
el.grid.addEventListener("change", () => { el.gridFlag.hidden = !el.grid.checked; render(); });
el.viewR.addEventListener("input", () => {
  state.viewR = Number(el.viewR.value);
  el.viewRVal.textContent = `${state.viewR} mm`;
  render();
});
el.authorsBtn.addEventListener("click", () => {
  el.authors.hidden = !el.authors.hidden;
  el.authorsBtn.setAttribute("aria-expanded", String(!el.authors.hidden));
});

// Scrub by dragging on the charts.
for (const [canvas, key] of [[el.chartR, "r"], [el.chartD, "d"]]) {
  const move = (ev) => {
    const map = chartMappers[key];
    if (!map) return;
    state.t = map(ev.clientX - canvas.getBoundingClientRect().left);
    render();
  };
  canvas.addEventListener("pointerdown", (ev) => { canvas.setPointerCapture(ev.pointerId); move(ev); });
  canvas.addEventListener("pointermove", (ev) => { if (canvas.hasPointerCapture(ev.pointerId)) move(ev); });
}

async function readFile(file) {
  if (file.size > MAX_FILE_BYTES) throw new Error(`${file.name}: file is larger than 20 MB.`);
  return parseTrajectoryCsv(await file.text(), file.name);
}

el.gtFile.addEventListener("change", async () => {
  showError("");
  const file = el.gtFile.files[0];
  el.gtFile.value = "";
  if (!file) return;
  try {
    state.real = await readFile(file);
    state.realName = file.name;
    el.realStatus.textContent = `${file.name} · ${state.real.t.length} rows`;
    el.modeBanner.textContent = "GROUND TRUTH LOADED (YOUR FILE, NOT VERIFIED BY THIS PAGE)";
    recomputeEnd();
    render();
  } catch (e) {
    showError(e.message);
  }
});

el.ghostFile.addEventListener("change", async () => {
  showError("");
  const file = el.ghostFile.files[0];
  el.ghostFile.value = "";
  if (!file) return;
  try {
    const traj = await readFile(file);
    addSpecimen({ label: `Ghost ${state.specimens.length + 1}`, run: file.name, traj });
    render();
  } catch (e) {
    showError(e.message);
  }
});

new ResizeObserver(() => render()).observe(el.polar);
window.addEventListener("resize", render);

// ---- boot ----
(async function boot() {
  el.viewRVal.textContent = `${state.viewR} mm`;
  try {
    for (const p of PRELOADED) {
      const res = await fetch(p.file);
      if (!res.ok) throw new Error(`${p.file}: HTTP ${res.status}`);
      addSpecimen({ label: p.label, run: p.run, traj: parseTrajectoryCsv(await res.text(), p.file), claim: p.claim, verdict: p.verdict });
    }
  } catch (e) {
    showError(`Could not load the bundled data (${e.message}). Serve this folder over HTTP (for example: python3 -m http.server) instead of opening the file directly.`);
  }
  render();
})();
