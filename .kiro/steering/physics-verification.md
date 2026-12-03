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
- Never change `verify/`, the tolerances below, or the hook files to make a check pass.
- If you think a check itself is wrong, stop and ask the project owner. Do not work around it.
- Report the fix in the run log.

## Tolerances (set by project owner)
| Name | Meaning | Value | Basis |
|---|---|---|---|
| `TOL_E_STEP` | allowed relative energy increase per step with dissipation | 1e-9 | `TOL_E_DRIFT` / N, assuming N ~ 1e4 steps |
| `TOL_E_DRIFT` | allowed relative total energy drift without dissipation | 1e-5 | 2·δx / L, with δx = 0.055 mm and L = 3 m (assumed path length) |
| `TOL_L` | allowed relative Lz drift without dissipation | 1e-5 | δx / L |
| `TOL_CONV` | max position difference, dt vs dt/2 | 0.05 mm | 0.1 px at ~0.55 mm/px (4K, camera at 1,550 mm) |

Relative means a fraction of the reference energy (or of Lz), not an absolute value.

Provisional. Set on 22 Nov 2026 by the project owner, before any run with real footage.
Recalibrate after the first tracking run (path length L), after camera calibration on the
membrane plane (pixel size), and once `dt` is fixed (number of steps N). Anchor for all four:
the numerical error must stay below about 0.1 px of tracking resolution over a full run.
