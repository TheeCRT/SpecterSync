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

// Viewer thresholds. Provisional, and NOT the steering tolerances in
// .kiro/steering/physics-verification.md, which apply to the full simulation output.
export const TOL_FRAC = 0.1; // acceptable error = 10% of the reference's radius
export const TOL_MIN_MM = 2; // floor, so the band never collapses near the centre

// Limits.
export const MAX_FILE_BYTES = 20 * 1024 * 1024;

// Colours. Cyan is reserved for the real ball and orange for drift; no ghost uses either.
export const TRUTH = "#52E0CE";
export const DRIFT = "#FF8A3D";
export const GHOST_COLORS = ["#C77DFF", "#FF7AC8", "#FFE066", "#9D8CFF"];

// Display order of the bundled ghost files (ghost_<tag>.csv).
export const BUNDLED_GHOST_ORDER = ["v0", "L1", "L2", "L3"];
