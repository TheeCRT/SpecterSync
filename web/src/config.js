// Single source for every number the viewer shows or uses. No DOM access.

// Rig, from .kiro/steering/product.md (as built).
export const D_WELL_MM = 1000; // ring inner Ø 1,000 mm = free membrane
export const R_WELL_M = D_WELL_MM / 2000; // clamp radius (rim), 0.5 m
export const R_CENTRAL_M = 36.512e-3 / 2; // central steel ball, D = 36.512 mm
export const R_ORBIT_M = 6.35e-3 / 2; // orbiting steel ball, D = 6.350 mm
export const CONTACT_M = R_CENTRAL_M + R_ORBIT_M; // 21.431 mm

// Physics used by the position-based estimates (web-viewer Requirement 7).
export const G = 9.81; // m/s²
// Kinetic energy per unit mass of a rolling solid sphere: (1/2 + 1/5)·v² = 0.7·v².
export const ROLL_FACTOR = 0.7;

// Time base of both input layouts: one row per 1/120 s.
export const ROW_DT_S = 1 / 120;
export const ROW_DT_REL_TOL = 0.01; // warn when the median spacing is off by more than 1%

// Central mass position in the ring frame (origin = ring centre). Decision by the data owner,
// data pack K11_041226 (4 Dec 2026). Positions are never transformed; radius, angle and Lz
// are taken about this point.
export const CENTRAL_X_M = 0.0234;
export const CENTRAL_Y_M = 0.0131;
// Contact: flag-6 threshold and the simulation's stop condition, (Dc/2 + Do/2) x 1.1.
export const CONTACT_FACTOR = 1.1;
export const CONTACT_STOP_M = CONTACT_M * CONTACT_FACTOR; // 23.574 mm

// Acceptable error = UD_MULT x u_D_mm of the real ball (2 sigma of the tracked position).
// Real ball only, free-roll rows only. NOT a steering tolerance from
// .kiro/steering/physics-verification.md, which applies to the full simulation output.
export const UD_MULT = 2;

// Real-ball flags (track file). 1 is the only span compared with a ghost.
export const FREE_FLAG = 1;
export const SHOWN_FLAGS = new Set([1, 4, 5, 6]); // 0, 2, 3 and unknown values are not drawn
export const FLAG_LABELS = { 1: "free roll", 4: "stopped", 5: "on the rail", 6: "hit central mass" };
export const MAX_FREE_GAP_ROWS = 1.5; // two flag-1 rows further apart than this break the span

// Site version, shown in the footer of index.html and present.html (as static text, so it
// shows without JavaScript). tests/version.test.js fails if the pages disagree with this.
// Patch (1.0.x): fixes, wording, layout, bundled data. Minor (1.x.0): a new feature.
export const VERSION = "1.1.1";

// Limits.
export const MAX_FILE_BYTES = 20 * 1024 * 1024;

// Colours. Cyan is reserved for the real ball and orange for drift; no ghost uses either.
export const TRUTH = "#52E0CE";
export const DRIFT = "#FF8A3D";
export const GHOST_COLORS = ["#C77DFF", "#FF7AC8", "#FFE066", "#9D8CFF"];

// Display order of the bundled ghost files (ghost_<tag>.csv).
export const BUNDLED_GHOST_ORDER = ["v0", "L1", "L2", "L3"];
