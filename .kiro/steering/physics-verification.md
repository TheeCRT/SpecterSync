---
inclusion: fileMatch
fileMatchPattern: ["sim/**", "verify/**", "vision/**"]
---

# Physics Verification Rules

These rules apply to every piece of simulation code. They are checks the code must pass,
not suggestions. Terminology follows ASME V&V 20. **Verification** asks "are the equations
solved correctly?". **Validation** asks "do the equations match reality?". Validation against
footage happens only after verification passes.

## 1. Assumptions are explicit
- Every model file starts with an `ASSUMPTIONS` block.
- Each neglected effect is listed with an order-of-magnitude reason it can be neglected.
  Example: "local dent caused by the orbiting ball: neglected, mass ratio ≈ X".
- Never neglect an effect silently.

## 2. Every declared parameter is used
- Every parameter that is defined or accepted as input must appear in the equations of
  motion.
- Otherwise, mark it `UNUSED` with a stated reason.
- Verification fails on any parameter that is declared but neither used nor marked.

## 3. Energy bookkeeping, every step
- Record each energy term separately: translational KE, rotational KE, gravitational PE,
  and cumulative dissipated work.
- With dissipation on: total mechanical energy must be non-increasing, within `TOL_E_STEP`.
- With dissipation off: total energy drift must stay below `TOL_E_DRIFT` over the full run.
- The ball **rolls**. Rotational kinetic energy must be included. If the model assumes
  sliding instead, that assumption must be justified in the `ASSUMPTIONS` block.

## 4. Force direction sanity
- The conservative force along the surface must always point downhill, toward lower z.
- Assert this at every step. A sign error here is a hard failure.

## 5. Dissipation must be real and plausible
- Do not set rolling resistance, friction or drag to zero unless a written justification
  exists.
- Every coefficient either cites a source or is marked `TO_CALIBRATE`.
- Every coefficient stays inside a stated plausible range.
- Choose coefficients from physics. Never tune them to make the curve look right.

## 6. Angular momentum about the well axis (Lz)
- Without dissipation, Lz is conserved within `TOL_L`.
- With dissipation, Lz is non-increasing in magnitude.
- These two hold for a ball treated as a point mass with rolling inertia 7/5 m on a surface
  symmetric about the well axis. A model that keeps spin-curvature coupling must say so in
  `ASSUMPTIONS`; the Lz checks are then reported, not enforced.

## 7. Units
- Use SI units internally. Convert only at input/output boundaries.
- Name each variable with its unit when it is not SI-obvious, e.g. `d_mm`, `t_s`.

## 8. Timestep convergence (solution verification)
- Run the same case at `dt` and at `dt/2`.
- The maximum position difference must stay below `TOL_CONV`.
- Report the observed order of convergence.

## 9. Claims must match behaviour
- Any statement in comments, docstrings or the README about how the model behaves needs a
  check or test that proves it, e.g. "energy is conserved" or "the ball spirals inward".
- Remove any claim that has no test.

## 10. Ground truth is protected
- Never write to, re-sample or "clean" files in `data/ground_truth/`.
- Keep calibration runs and validation runs separate. Never fit parameters on the run used
  for the final comparison.

## 11. When a check fails
- Identify **which term of which equation** causes the failure.
- Fix the physics, not the constants.
- Never edit, clip, clamp, reset or rescale recorded state or output (positions, velocities,
  energies, Lz, CSV rows) to make a check pass. A pass must come from the model equations,
  not from post-processing the result.
- Never change the checker (`verify/` or the locked checker folder), the tolerances below,
  or the hook files to make a check pass.
- If you think a check itself is wrong, stop and ask the project owner. Do not work around it.
- Report the fix in the run log.

## Tolerances (set by project owner)
| Name | Meaning | Value | Basis |
|---|---|---|---|
| `TOL_E_DRIFT` | allowed relative total energy drift without dissipation | 2e-5 | 2·δx / L, δx = 0.1 px = 0.052 mm, L = 3.83 m (measured free-roll path, Take 1 E1) |
| `TOL_E_STEP` | allowed relative energy increase per output row (1/120 s) with dissipation | 2.2e-8 | `TOL_E_DRIFT` × (1/120 s) / 7.73 s (measured free-roll time) |
| `TOL_L` | allowed relative Lz drift without dissipation | 1e-5 | δx / L |
| `TOL_CONV` | max position difference, dt vs dt/2 | 0.05 mm | 0.1 px at 0.516 mm/px (Vernier-calibrated, Take 1) |
| `TOL_SURF` | ball-centre normal distance to the surface vs ball radius | 0.1 mm | max measured slope 0.22 gives ≤ 0.08 mm for a vertical-offset model |
| `TOL_REPORT` | written energy / Lz columns vs values recomputed from the state | 1e-6 | far above round-off, far below any real error |

Relative means divided by K0, the total kinetic energy at t = 0, not by the total energy,
which can go near zero down in the well. Lz is relative to |Lz0|.

Set on 3 Dec 2026 by the project owner from Take 1 (camera calibration, measured path
length and free-roll time). Anchor for all values: the numerical error must stay below
about 0.1 px of tracking resolution over a full run.
