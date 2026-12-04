# Requirements Document

## Introduction
This spec covers a simulation of a steel ball rolling on a stretched spandex membrane that is
deformed by a central mass. The ball leaves a release rail near the rim and spirals inward.
The output is overlaid on real footage of the same experiment. All rules in
`.kiro/steering/physics-verification.md` apply.

An external checker, owned by the project owner, runs the simulation after every model
change. This spec only covers the simulation and its outputs. Comparison with the real ball
(Validation) is done outside this spec.

## Glossary
- **Central mass**: steel ball bearing that makes the well in the membrane.
- **Orbiting ball**: the small steel ball that rolls on the membrane.
- **Well axis**: the vertical line through the centre of the central mass.
- **Rig frame**: the x-y frame used by the tracking data. Origin at the ring centre, axes as
  set by the project owner.
- **Sim frame**: origin on the well axis at the ring plane, z up. x and y axes parallel to
  the rig frame and pointing the same way.
- **Clamp radius (R_clamp)**: radius of the ring inner edge where the fabric is held, measured
  from the ring centre.
- **Contact distance**: horizontal distance from the orbiting-ball centre to the well axis at
  which the ball touches the central mass, times contact_factor.
- **mu_rr**: rolling-resistance coefficient. Measured as energy lost per metre rolled,
  divided by m_orbit x g.
- **Parameter file**: `data/rig/rig_params.yaml`.

## Requirements

### Requirement 1: Parameter input
**User Story:** As the experimenter, I want to enter the rig parameters, so that the
simulation matches the physical setup.

#### Acceptance Criteria
1. WHEN a parameter file is loaded THE SYSTEM SHALL read, in SI units:
   - m_orbit, d_orbit (orbiting ball mass and diameter)
   - m_central, d_central (central mass mass and diameter)
   - R_clamp
   - ring_centre_xy (ring centre position in the sim frame)
   - mu_rr and dissipation (true or false)
   - surface (see Requirement 2)
   - x0, y0, vx0, vy0 (initial state in the sim frame)
   - dt, t_max, contact_factor
2. IF any parameter is missing, out of its plausible range, or in an unexpected unit THEN
   THE SYSTEM SHALL stop and name the parameter.
3. THE SYSTEM SHALL default to the values in the parameter file.
4. THE SYSTEM SHALL be run as `python -m sim.run --params <yaml> --out <csv>`, and SHALL
   behave the same for any parameter file of the same form. It SHALL NOT contain code that
   depends on the name of a test case or a file name.

### Requirement 2: Membrane surface
**User Story:** As the experimenter, I want the surface shape to come from either a
measurement or a stated model, so that I know where the shape came from.

#### Acceptance Criteria
1. THE SYSTEM SHALL support these surface sources:
   - measured: a profile z(r) from `data/profile/`, r measured from the well axis,
     symmetric about the well axis
   - flat: z = 0 everywhere
2. THE SYSTEM SHALL record the selected source in the run header.
3. WHEN the measured source is used THE SYSTEM SHALL interpolate smoothly enough to give
   continuous slope and curvature. It SHALL report the interpolation method.

### Requirement 3: Motion model
**User Story:** As the experimenter, I want the ball's motion to follow real physics, so
that the ghost tracks the real ball.

#### Acceptance Criteria
1. THE SYSTEM SHALL model the ball as rolling on the surface.
2. WHEN dissipation is true THE SYSTEM SHALL apply rolling resistance as a force of size
   mu_rr x m_orbit x g, opposite to the velocity.
3. WHEN dissipation is false THE SYSTEM SHALL apply no dissipation of any kind.
4. THE SYSTEM SHALL list every neglected effect in an `ASSUMPTIONS` block, each with an
   order-of-magnitude reason.

### Requirement 4: Output
**User Story:** As the experimenter, I need the simulation state at every frame, so that it
can be checked and compared.

#### Acceptance Criteria
1. THE SYSTEM SHALL write a CSV with one row per 1/120 s, starting at t = 0, plus one last
   row holding the state at the stop. Columns:
   - t
   - x, y, z (ball centre)
   - vx, vy, vz
   - KE_trans, KE_rot, PE, W_diss
   - Lz (about the well axis)
2. THE SYSTEM SHALL use the sim frame and SI units.
3. THE SYSTEM SHALL write every number with at least 15 significant digits.
4. THE SYSTEM SHALL write a header with:
   - parameters
   - surface source
   - integrator and dt
   - stop reason
   - git commit hash
5. THE SYSTEM SHALL NOT write the wall-clock time or date anywhere in the CSV.

### Requirement 5: Termination
#### Acceptance Criteria
1. WHEN the horizontal distance from the ball centre to the well axis is less than or equal
   to (d_central/2 + d_orbit/2) x contact_factor THE SYSTEM SHALL stop and record
   "contact".
2. WHEN the distance from the ball centre to ring_centre_xy is greater than or equal to
   R_clamp - d_orbit/2 THE SYSTEM SHALL stop and record "clamp".
3. WHEN t_max is reached THE SYSTEM SHALL stop and record "t_max".
4. THE SYSTEM SHALL test conditions 1 and 2 at every solver step, not only at output rows.

### Requirement 6: Ghost export
**User Story:** As the web viewer, I need the simulated ball in the same frame and time base
as the tracking data, so that the ghost lines up with the video.

#### Acceptance Criteria
1. WHEN run with `--export-ghost <tag>` THE SYSTEM SHALL also write `runs/ghost/ghost_<tag>.csv`
   with columns frame, t_s, x_mm, y_mm, z_mm, where:
   - x_mm = 1000 (x - ring_centre_xy[0]), y_mm = 1000 (y - ring_centre_xy[1]), z_mm = 1000 z
   - t_s = export.t0_s + t
   - frame = export.frame0 + k, k = row number of the main output
2. IF `runs/ghost/ghost_<tag>.csv` already exists THEN THE SYSTEM SHALL stop without
   writing and say so. A ghost file is never overwritten.
3. THE SYSTEM SHALL read export.t0_s and export.frame0 from the parameter file.

### Requirement 7: Reproducibility
#### Acceptance Criteria
1. WHEN run twice with the same parameter file THE SYSTEM SHALL produce byte-identical
   output files.

## Out of scope
- Collision with the central mass. The run stops at contact (Requirement 5).
- The local dent caused by the orbiting ball's own weight. It must still be listed as a
  neglected effect, with justification.
- The verification checker itself. It is owned by the project owner.
- Validation against footage.
- Multiple central masses.
- Spaghettification.
