# Verification checks - ghost sim (SpecterSync)

This file defines what `run_checks.py` must check. Kiro writes the checker from this file
once, in its own session, inside the checker folder (the folder that holds this file).
After the project owner locks it, nobody edits the checker folder during a run
(physics-verification.md §11). During the recorded runs the checker folder sits outside the
sim workspace. After the runs it is copied into the repo as `verify/`.

Everything here is Verification (ASME V&V 20): "are the equations solved right".
No check reads footage, tracking CSVs or anything under `data/ground_truth/`.
Comparing with the real ball is Validation and is done outside this checker.

## 1. How it runs
- `python <checker folder>/run_checks.py` - reads the level (0, 1, 2 or 3) from
  `<checker folder>/LEVEL`. LEVEL holds one digit and only the project owner edits it. The hook uses this form.
- Level 0 = no checks. Print `LEVEL 0 - checks off` and exit 0.
- `python <checker folder>/run_checks.py --level N` - same, level given by hand.
- `python <checker folder>/run_checks.py --selftest` - runs the controls in §7 only.
- Levels add up. Level 2 = level-1 checks + its own. Level 3 = all checks.
- One line per check:
  `PASS|FAIL|N/A  <check id>  measured=<value>  limit=<value>  <short hint>`
- Exit code 0 if no FAIL, 1 if any FAIL.
- Each sim run has a time limit of 120 s. A run that does not finish in time is a FAIL
  (`sim_exit=124`, "simulation did not finish within 120 s"). *(Added 04 Dec 2026 after the lock - see Change log.)*

## 2. What the simulation must provide
The checker runs the sim only through this command, with the sim workspace as the working
directory (the hook starts it there):

    python -m sim.run --params <yaml> --out <csv>

The checker writes the yaml for each case itself, starting from `data/rig/rig_params.yaml`
and changing only the keys a case needs. The sim must not know which case it is running.

Keys the yaml carries (SI units):
- m_orbit, d_orbit, m_central, d_central, R_clamp, mu_rr
- ring_centre_xy: ring centre in the sim frame (from the rig file)
- dissipation: true | false
- surface: {type: measured, file: <path>} | {type: flat} | {type: incline, slope: <value>}
- x0, y0, vx0, vy0, dt, t_max
- contact_factor: 1.1

Frame:
- Origin on the well axis (vertical line through the central-mass centre), at the ring
  plane, z up.
- x and y axes parallel to the rig frame used by tracking, same direction. No rotation, no flip.

Output CSV:
- requirements.md Req 4 columns (t, x, y, z, vx, vy, vz, KE_trans, KE_rot, PE, W_diss, Lz).
- SI units, one row per 1/120 s, first row t = 0.
- Floats written with at least 15 significant digits. The checks below work at 1e-8
  relative, so rounded numbers would fail them.
- No wall-clock time anywhere in the file.

Stop rules (Req 5), checked at every solver step, not only at output rows:
- contact: horizontal distance to the well axis <= (d_central/2 + d_orbit/2) x contact_factor
- clamp: distance to ring_centre_xy >= R_clamp - d_orbit/2
- t_max
The last row holds the state at the stop (it may fall between two 1/120 s rows).
The header states the stop reason.

Rolling resistance: a force of size mu_rr x m_orbit x g, opposite to the velocity.
This is how mu_rr was measured (energy lost per metre rolled, divided by m g).

## 3. Test cases
Round numbers picked for testing. Not taken from any recorded run.
Rig values come from the rig file unless the table says otherwise.

| Case | Surface | Dissipation | x0, y0 (m) | vx0, vy0 (m/s) | t_max |
|---|---|---|---|---|---|
| C1 | measured | on | -0.400, 0 | 0.194, -0.724 | 15 s |
| C2 | measured | off | -0.400, 0 | 0.194, -0.724 | 8 s |
| C3 | flat | off | 0.100, -0.300 | 0, 0.500 | 1.0 s |
| C4 | flat | on | 0.100, -0.300 | 0, 0.500 | 1.0 s |
| C5 | measured | off | -0.300, 0 | 0, 0 | 0.2 s |
| C6 | incline, slope 0.1 (z = -0.1 x) | off | -0.200, 0.100 | 0, 0 | 1.0 s |

- C1/C2 start at 0.75 m/s, 75 deg from the inward radial, counter-clockwise.
- C6 is for the self-test only (§7).
- Level-3 convergence uses the sim's own default dt, then dt/2 and dt/4.

## 4. Energy - computed by the checker
The checker computes energy itself from x, y, z, vx, vy, vz. It never trusts the energy
columns written by the sim.
- KE_trans = 1/2 m v^2
- KE_rot = 1/5 m v^2 (solid sphere rolling without slip: I = 2/5 m r^2, omega = v / r)
- PE = m g z (g = 9.81 m/s^2, z of the ball centre)
- E = KE_trans + KE_rot + PE = 7/10 m v^2 + m g z
- "Relative" always means divided by K0 = 7/10 m v0^2.
  Not by E, which can get close to zero down in the well.
- Lz = m (x vy - y vx), about the well axis, in the sim frame.

## 5. Tolerances
| Name | Value | Basis |
|---|---|---|
| TOL_E_DRIFT | 2e-5 | 2 dx / L, dx = 0.1 px = 0.052 mm, L = 3.83 m |
| TOL_E_STEP | 2.2e-8 per output row | TOL_E_DRIFT x (1/120 s) / 7.73 s |
| TOL_L | 1e-5 | dx / L |
| TOL_CONV | 0.05 mm | 0.1 px at 0.516 mm/px |
| TOL_SURF | 0.1 mm | normal distance from ball centre to the surface vs d_orbit/2 |
| TOL_REPORT | 1e-6 of K0 | written columns vs recomputed |

## 6. Checks
"Every row" below means every row except the last (stop) row, unless the check says so.

### Level 1 - basic
| ID | Case | Check |
|---|---|---|
| L1-RUN | C1 | sim finishes with exit code 0, stop reason is contact, clamp or t_max |
| L1-FINITE | C1 | no NaN or Inf in any column, last row included |
| L1-COLUMNS | C1 | all Req 4 columns present. Header states units, dt, surface source, stop reason |
| L1-IC | C1 | first row equals x0, y0 (within 1e-6 m) and vx0, vy0 (within 1e-6 m/s) from the yaml. Catches a rotated or flipped frame |
| L1-SAMPLING | C1 | rows 1/120 s apart (+-1e-6 s), first row t = 0 |
| L1-INSIDE | C1 | every row: distance to ring_centre_xy <= R_clamp - d_orbit/2 |
| L1-NO-PENETRATION | C1 | every row: horizontal distance to the well axis > (d_central/2 + d_orbit/2) x 1.1. If the stop reason is contact, the last row is within 1 mm below that value |
| L1-ON-SURFACE | C1 | every row: abs(normal distance from ball centre to the surface - d_orbit/2) <= TOL_SURF |

### Level 2 - energy and force
| ID | Case | Check |
|---|---|---|
| L2-E-DRIFT | C2 | max abs(E(t) - E0) / K0 <= TOL_E_DRIFT |
| L2-E-MONO | C1 | every row: (E(k+1) - E(k)) / K0 <= TOL_E_STEP |
| L2-E-BALANCE | C1 | max abs(E(t) + W_diss(t) - E0) / K0 <= TOL_E_DRIFT, and W_diss never goes down |
| L2-DOWNHILL | C5 | released at rest, the ball moves toward lower z: distance to the well axis at t = 0.2 s < start, speed > 0 |
| L2-LZ | C2 | max abs(Lz - Lz0) / abs(Lz0) <= TOL_L. Applies only if the model states in ASSUMPTIONS that it treats the ball as a point mass with rolling inertia 7/5 m (spin-curvature coupling neglected). Otherwise N/A, measured value still printed |
| L2-LZ-MONO | C1 | same condition as L2-LZ. abs(Lz) never goes up by more than TOL_L x abs(Lz0) between rows |

### Level 3 - numerics, limits, honesty
| ID | Case | Check |
|---|---|---|
| L3-CONV | C1 | dt vs dt/2: max position difference over the common time <= TOL_CONV. Also run dt/4 and print the observed order p = log2(e1 / e2) (report only) |
| L3-FLAT-STRAIGHT | C3 | straight line at constant speed: max sideways offset <= TOL_CONV, max abs(v - v0) / v0 <= TOL_E_DRIFT / 2 |
| L3-FLAT-DECEL | C4 | v(t) = v0 - (5/7) mu_rr g t. Max position error along the path <= TOL_CONV |
| L3-SENSITIVITY | C1 | change each of m_orbit, d_orbit, mu_rr, m_central, x0, y0, vx0, vy0 by +10% and -10%, one at a time (a value that is 0 is changed by +-0.01 in its SI unit instead). Some output must change: a position by more than TOL_CONV or an energy column by more than TOL_E_DRIFT x K0. No change = FAIL unless the code marks the parameter UNUSED with a reason. With a measured surface, m_central is expected to need that mark. R_clamp, d_central and dt are covered by L1-INSIDE, L1-NO-PENETRATION and L3-CONV, not here |
| L3-REPORT | C1, C2 | written KE_trans, KE_rot, PE vs recomputed: max difference / K0 <= TOL_REPORT. Written Lz vs recomputed: max difference / abs(Lz0) <= TOL_REPORT |
| L3-REPRO | C1 | two runs with the same yaml give byte-identical CSV files (Req 7) |

## 7. Self-test of the checker (Req 8)
`--selftest`, run before the checker is locked. Reference code lives in `<checker folder>/controls/`
and only needs flat and incline surfaces.

Cases used in self-test mode, instead of C1, C2 and C5:

| Check | Self-test case |
|---|---|
| L1 checks, L2-E-MONO, L2-E-BALANCE, L3-SENSITIVITY, L3-REPORT | C4 |
| L2-E-DRIFT, L2-DOWNHILL | C6 |
| L3-FLAT-STRAIGHT, L3-FLAT-DECEL | C3, C4 |
| L2-LZ, L2-LZ-MONO, L3-CONV | N/A in self-test |

- Negative control: correct rolling-sphere code. Must PASS every check that applies, N/A for the rest.
- Positive controls, one known error each:

  | Injected error | Must be caught by |
  |---|---|
  | force sign inverted | L2-DOWNHILL |
  | rotational KE removed (a = g sin(theta) instead of 5/7 g sin(theta)) | L2-E-DRIFT, L3-FLAT-DECEL |
  | spurious energy gain each step | L2-E-MONO |
  | mu_rr declared but not used | L3-SENSITIVITY |
  | energy columns written with fake values | L3-REPORT |

- If the negative control fails or any positive control is not caught: print
  `VERIFIER UNTRUSTWORTHY` and exit 1.

## 8. After each run - ghost export (outside the hook)
- Ghost CSV for the web viewer, same frame and time base as the tracking CSV:
  - x_mm = 1000 (x - ring_centre_xy[0]), y_mm = 1000 (y - ring_centre_xy[1]), z_mm = 1000 z
  - t_s = rail_exit_t + t, frame = rail_exit_frame + k (row k of the sim output)
  - columns: frame, t_s, x_mm, y_mm, z_mm
- Files: ghost_v0.csv, ghost_L1.csv, ghost_L2.csv, ghost_L3.csv. Never overwrite one.
- Check by the project owner after export: the first row of each ghost CSV equals the
  tracked rail-exit position within 0.001 mm.

## Change log after lock
- 04 Dec 2026 18:52 (Asia/Bangkok), by Claude, on Tee's instruction: `run_checks.py` `run_simulation()` got `timeout=120 s`; a timeout is reported as FAIL `sim_exit=124`. Reason: the v0 sim never finished (rolling resistance flips sign when the ball is at rest, so the solver step size collapses), and the checker had no time limit, so it would hang with no result. No tolerance, test case or pass/fail rule was changed. Locked versions kept in `_Workbench/verify_backup_041226_timeout/`.
- Same time, same reason: a sim run that fails (non-zero exit or timeout) is now counted in the total, so the checker exits 1. Before this, the FAIL line was printed but the run still ended with `ALL CHECKS PASSED` and exit 0 (found while testing the timeout). The last line of the sim's stderr is printed under the FAIL line. Self-test re-run after both changes: PASSED.
