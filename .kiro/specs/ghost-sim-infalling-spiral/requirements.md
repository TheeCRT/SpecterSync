# Requirements — Ghost Simulation: Infalling Spiral Orbit

## Introduction
This spec covers a simulation of a steel ball rolling on a stretched spandex membrane that is
deformed by a central mass. The ball is released near the rim and spirals inward. The output
is overlaid on real footage of the same experiment. All physics rules in
`.kiro/steering/physics-verification.md` apply.

## Requirement 1 — Parameter input
**User story:** As the experimenter, I want to enter the rig parameters, so that the
simulation matches the physical setup.

Acceptance criteria:
1. WHEN a parameter file is loaded THE SYSTEM SHALL read the following:
   - clamp radius R (radius where the fabric is held by the ring inner edge, 500 mm)
   - central-mass diameter and measured mass
   - orbiting-ball diameter and measured mass
   - initial position
   - initial speed
   - initial direction angle
   - surface-profile source
2. IF any parameter is missing, out of its plausible range, or in an unexpected unit THEN
   THE SYSTEM SHALL stop and name the parameter.
3. THE SYSTEM SHALL default to the values in `data/rig/rig_params.yaml`.

## Requirement 2 — Membrane surface
**User story:** As the experimenter, I want the surface shape to come from either a
measurement or a stated model, so that I know where the shape came from.

Acceptance criteria:
1. THE SYSTEM SHALL support two surface sources:
   - (a) a measured profile z(r) from `data/profile/`
   - (b) an analytical model with its assumptions listed
2. THE SYSTEM SHALL record the selected source in the run header.
3. WHEN source (a) is used THE SYSTEM SHALL interpolate smoothly enough to give continuous
   slope and curvature. It SHALL report the interpolation method.

## Requirement 3 — Motion model
**User story:** As the experimenter, I want the ball's motion to follow real physics, so
that the ghost tracks the real ball.

Acceptance criteria:
1. THE SYSTEM SHALL model the ball as rolling on the surface.
2. THE SYSTEM SHALL include at least one dissipation mechanism, with justification and a
   plausible range.
3. THE SYSTEM SHALL list every neglected effect in an `ASSUMPTIONS` block, each with an
   order-of-magnitude reason.

## Requirement 4 — Output
**User story:** As the web viewer, I need simulation output in the same frame and time base
as the vision output, so that the overlay lines up.

Acceptance criteria:
1. THE SYSTEM SHALL write a CSV with one row per frame at 120 Hz. Columns:
   - t
   - x, y, z
   - vx, vy, vz
   - KE_trans, KE_rot, PE, W_diss
   - Lz
2. THE SYSTEM SHALL use a coordinate frame with:
   - origin at the well centre in the rest plane of the ring
   - z pointing up
   - SI units
3. THE SYSTEM SHALL write a header with:
   - parameters
   - surface source
   - integrator and dt
   - git commit hash

## Requirement 5 — Termination
Acceptance criteria:
1. WHEN the ball reaches contact with the central mass THE SYSTEM SHALL stop and record the
   reason.
2. WHEN the ball crosses the clamp radius R THE SYSTEM SHALL stop and record the reason.
3. WHEN t_max is reached THE SYSTEM SHALL stop and record the reason.

## Requirement 6 — Verification
**User story:** As the experimenter, I want automatic checks after every model change, so
that physics errors are caught before validation.

Acceptance criteria:
1. THE SYSTEM SHALL provide a verification command. It SHALL run all checks in
   `physics-verification.md` §2–§8.
2. THE SYSTEM SHALL produce a pass/fail report naming each failing check and the equation
   term responsible.
3. IF any check fails THEN THE SYSTEM SHALL exit with a non-zero code.
4. THE SYSTEM SHALL support a quick mode (a single short run) and a full mode (including the
   dt/2 convergence test).

## Requirement 7 — Reproducibility
Acceptance criteria:
1. WHEN run twice with identical inputs THE SYSTEM SHALL produce identical output files.

## Requirement 8 — Verification of the verifier
**User story:** As the experimenter, I want proof that the verification checks themselves
work, so that a passing report actually means something.

Acceptance criteria:
1. THE SYSTEM SHALL include at least one negative-control case: known-correct reference code
   with an analytical solution. Example: a solid sphere rolling without slipping down an
   incline, both with and without linear viscous damping. A negative control SHALL pass
   every check that applies to it.
2. THE SYSTEM SHALL include positive-control cases. Each one injects exactly one known error
   into otherwise correct code:
   - inverted force sign
   - rotational kinetic energy removed
   - spurious energy gain
   - a declared parameter left unused
   The verifier SHALL flag each case and name the check responsible.
3. IF a negative control fails, or a positive control is not flagged, THEN THE SYSTEM SHALL
   report the verification suite as untrustworthy and exit with a non-zero code.
4. THE SYSTEM SHALL report a check that does not apply to a control case as N/A, not as
   pass or fail.

## Out of scope
- The local dent caused by the orbiting ball's own weight. It must still be listed as a
  neglected effect, with justification.
- Multiple central masses.
- Spaghettification.
- Validation against footage. That is a separate spec, run after verification passes.
