# Requirements Document

## Introduction
The web viewer is the instrument a judge actually sees. It plays back recorded trajectories
on a top-down view of the gravity well: the real ball tracked from footage (ground truth)
and the AI-written simulations of it (ghosts). When a ghost's physics is wrong, it drifts
away from the real ball and the viewer makes the drift visible without asking the viewer
to read a number.

The viewer reads exactly two file layouts, both at 120 Hz, in mm, with the origin at the
ring centre (the same axes as the 1:1 overhead clip): the tracked real ball (`E1_track.csv`)
and the ghost export (`ghost_<tag>.csv`, tags `v0`, `L1`, `L2`, `L3`). It does not read the
full simulation output and does no coordinate or time conversion.

The viewer also shows, from positions alone, an estimate of whether each ghost keeps energy
and angular momentum the way its physics should, and how much of the run each ghost stays
close to the real ball (Validation). These estimates are not the Verification checks: those
run on the full simulation output in `verify/` against the tolerances in
`.kiro/steering/physics-verification.md`.

This spec builds on the viewer already in `web/`. It does not cover footage-to-trajectory
extraction (`vision/`), the simulation itself (`ghost-sim-infalling-spiral`), or the
presentation page (`presentation-site`).

Disclosure: an earlier prototype of this viewer was built on kiro.dev during the submission
period, outside this repository. This spec takes its layout and behaviour and re-implements
them on top of the viewer in `web/`.

Hard deadline: Kiroween 2026 submissions close 4 Dec 2026, 2:00 pm PT (5 Dec 2026, 05:00
Asia/Bangkok). Requirements marked **[MUST]** ship first. **[SHOULD]** items are done only
after every [MUST] works.

## Glossary
- **Track file**: the real-ball trajectory extracted from footage, e.g. `E1_track.csv`.
  Read-only ground truth.
- **Ghost file**: the ghost export of `ghost-sim-infalling-spiral` Requirement 6,
  `ghost_<tag>.csv`.
- **Tag**: the part of a ghost file name between `ghost_` and `.csv`, e.g. `L2`.
- **Ghost**: a trajectory read from a ghost file. Drawn in purple tones.
- **Real ball**: the trajectory read from a track file.
- **Focused ghost**: the one ghost the telemetry, drift and estimates refer to.
- **Reference**: what drift is measured against. The real ball when it is loaded and
  visible; otherwise the first other visible ghost.
- **Acceptable error**: 2 × `u_D_mm` of the real ball at that time, the 2-sigma
  measurement uncertainty of the tracked position (about 95%). Defined only against the real
  ball. It is not one of the steering tolerances.
- **Central mass**: the central steel ball, at (23.4, 13.1) mm in the ring frame (decision by
  the data owner, data pack of 4 Dec 2026). Radius, angle and Lz are taken about it.
- **Contact distance**: (R_central + R_orbit) × 1.1 = 23.574 mm, the flag-6 threshold and the
  simulation's stop condition.
- **K0**: kinetic energy at the first row, estimated from positions.
- **Rim**: the clamp radius, r = 500 mm (ring inner Ø 1,000 mm, `product.md`).
- **Bundled files**: copies in `web/data/` of the track file and the ghost files, loaded when
  the page opens.
- **Flag**: the state of the real ball in one row of the track file (Requirement 14).
- **Free-roll time**: a time at which the real ball is rolling freely on the fabric
  (flag 1). The only time a ghost is compared with the real ball.

## Requirements

### Requirement 1: Playback [MUST]
**User Story:** As a judge, I want to press one button and watch the orbit play, so that I
see the result without reading instructions.

#### Acceptance Criteria
1. WHEN the page loads THE SYSTEM SHALL load the bundled files, paused at the earliest
   `t_s` at which any trajectory is shown (Requirement 14.2), with no network request other
   than the page's own files and fonts.
2. THE SYSTEM SHALL use `t_s` from the files as the time axis, without shifting it.
3. WHEN the play button is pressed THE SYSTEM SHALL advance time at the selected speed
   (0.5×, 1×, 2×) and stop at the latest `t_s` of any loaded file.
4. THE SYSTEM SHALL provide Reset, a timeline scrubber, and the Space key to play or pause.
5. WHEN a trajectory has ended, or has not started yet, THE SYSTEM SHALL keep its nearest
   position and draw it at half opacity.
6. WHILE the user has `prefers-reduced-motion` set THE SYSTEM SHALL disable the screen
   flash, the ghost-figure bobbing and the flickering spark.

### Requirement 2: Plan view [MUST]
**User Story:** As a judge, I want a top-down view drawn to scale, so that distances I see
are real distances.

#### Acceptance Criteria
1. THE SYSTEM SHALL draw positions as read from the files: origin at the ring centre,
   +x to the right and +y up on screen, angles from +x counter-clockwise.
2. THE SYSTEM SHALL draw the rim as a solid circle at r = 500 mm about the origin, the
   central mass at (23.4, 13.1) mm at its real diameter (36.512 mm) with a minimum on-screen
   size, and angle ticks every 5° with labels every 30°. No position is transformed.
3. WHEN the calibration grid is on THE SYSTEM SHALL draw radius rings labelled in mm, every
   100 mm at full view and finer when zoomed.
4. WHEN the view radius is set below the rim THE SYSTEM SHALL draw the view edge dashed
   and state on the canvas that the rim is off-screen.
5. THE SYSTEM SHALL draw the real ball as a solid cyan path and marker, and each ghost as a
   dashed path and ring marker in its own colour. Cyan is reserved for the real ball and
   orange for drift; no ghost uses either.
6. THE SYSTEM SHALL state on the canvas that markers are not to scale.
7. WHERE Ghost Mode is on THE SYSTEM SHALL draw a ghost figure on the focused ghost, facing
   its direction of travel. The figure SHALL be drawn with canvas paths in code. No image
   file is used.

### Requirement 3: Loading trajectories [MUST]
**User Story:** As a developer, I want to drop the track and ghost files on the page, so
that I can compare a simulation with the real ball.

#### Acceptance Criteria
1. THE SYSTEM SHALL accept CSV files by file picker and by drag and drop, and SHALL read
   them in the browser only. It SHALL NOT upload, store or modify any file.
2. THE SYSTEM SHALL accept exactly two layouts, with optional `#` lines above the column
   row:
   - track file: `frame, t_s, x_mm, y_mm, z_mm, flag, u_D_mm`
   - ghost file: `frame, t_s, x_mm, y_mm, z_mm`

   E1 also has `flag` and `u_D_mm` at the end, and `z_mm` is empty. Read columns by name,
   not by position.
3. THE SYSTEM SHALL find each column by its exact name in the column row. A file is a track
   file when its columns include `flag` and `u_D_mm`; otherwise it is a ghost file.
4. THE SYSTEM SHALL require `frame`, `t_s`, `x_mm`, `y_mm` and `z_mm` in the column row.
   An empty `z_mm` cell SHALL be read as "no value", not as zero, and SHALL NOT make the row
   invalid.
5. THE SYSTEM SHALL convert positions from mm to m by dividing by 1000 and do no other
   conversion: no origin shift, rotation, time shift or resampling.
6. IF a file lacks a required column, has fewer than 3 valid rows, or is larger than 20 MB
   THEN THE SYSTEM SHALL reject it with a message that names the file and the reason.
7. IF rows are skipped (non-numeric `t_s`, `x_mm` or `y_mm`, or `t_s` not increasing) THEN
   THE SYSTEM SHALL report how many in the load message. It SHALL NOT skip rows silently.
8. IF the median row spacing differs from 1/120 s by more than 1% THEN THE SYSTEM SHALL
   say so in the load message and still load the file.
9. THE SYSTEM SHALL keep `flag` and `u_D_mm` with each row of the real ball and SHALL NOT
   delete, move or change any row. How each flag is shown and used is in Requirement 14.
10. WHEN a track file is loaded THE SYSTEM SHALL show only the focused ghost by default.
    Other ghosts stay in the list and can be switched back on.

### Requirement 4: Ghost list [MUST]
**User Story:** As a judge, I want to tell the ghosts apart and pick one, so that I can
compare each loop iteration with the real ball.

#### Acceptance Criteria
1. THE SYSTEM SHALL label each ghost with its tag, in the order `v0`, `L1`, `L2`, `L3` for
   the bundled files and in load order for others. A file without a `ghost_` prefix SHALL
   be labelled with its file name.
2. THE SYSTEM SHALL let the user pick the focused ghost and show or hide each trajectory.
3. THE SYSTEM SHALL show the real ball's file name in the list, or "waiting for track file"
   when none is loaded.

### Requirement 5: Telemetry and drift [MUST, except 5.5 SHOULD]
**User Story:** As a judge, I want to see how far the ghost is from where it should be, in
millimetres, while it plays.

#### Acceptance Criteria
1. THE SYSTEM SHALL show the current `t_s`, and the radius (mm) and angle (°) about the
   central mass of the real ball when loaded, otherwise of the focused ghost, and say which
   one is shown.
2. THE SYSTEM SHALL show drift = ‖P_focused − P_reference‖ in mm, both sampled at the same
   `t_s`, and as a percentage of Ø 1,000 mm, and SHALL label it as drift against the real
   ball or against another ghost.
3. THE SYSTEM SHALL draw the drift as a dashed orange line between the focused ghost and the
   reference.
4. WHILE the current time is outside the time range of either the focused ghost or the
   reference, or the reference is the real ball and the time is not a free-roll time
   (Requirement 14.5), THE SYSTEM SHALL show drift as "—" with the reason instead of a
   number.
5. [SHOULD] WHERE the ghost offset is set to ×5 or ×20 and the real ball is shown THE
   SYSTEM SHALL draw ghosts at the real position plus the stated multiple of their offset,
   and SHALL state the multiple on the canvas. Telemetry, charts and scores SHALL always use
   true positions.

### Requirement 6: Acceptable error [MUST, except 6.4 SHOULD]
**User Story:** As a judge, I want a visible signal when the ghost has gone too far, so that
I notice a physics error without reading numbers.

#### Acceptance Criteria
1. THE SYSTEM SHALL compute the acceptable error at a free-roll time t as 2 × `u_D_mm` of
   the real ball at t (linear between the two rows around t), and SHALL mark the focused
   ghost green when its drift d ≤ 2·u_D and red when d > 2·u_D.
2. WHEN the real ball is shown at a free-roll time THE SYSTEM SHALL draw a faint circle
   around it whose radius is the acceptable error.
3. WHEN divergence sparks are on and the focused ghost is red THE SYSTEM SHALL draw a spark
   between the focused ghost and the real ball.
3a. WHILE the reference is another ghost THE SYSTEM SHALL show the drift number only, with
   no colour, circle or spark, because no measurement uncertainty applies.
4. [SHOULD] WHEN drift first crosses the acceptable error during playback THE SYSTEM SHALL
   flash the screen once and, only if sound is on, play a short synthesised sound. Sound
   SHALL be off by default and use no audio files.

### Requirement 7: Physics estimate panel [MUST]
**User Story:** As a developer, I want a quick sign of whether a ghost keeps energy and
angular momentum, without being told it passed checks it was never given.

#### Acceptance Criteria
1. FOR each ghost THE SYSTEM SHALL estimate, from positions with central differences,
   energy per unit mass E/m = 0.7·(vx² + vy² + vz²) + g·z, with g = 9.81 m/s², and
   angular momentum per unit mass Lz/m = (x − xc)·vy − (y − yc)·vx about the central mass
   (xc, yc).
2. THE SYSTEM SHALL show ΔE as a percentage of K0 (net change and largest rise) and ΔLz as
   a percentage of |Lz0|, as values with no tick, cross, pass or fail.
3. THE SYSTEM SHALL state in the panel that these are estimates from positions, that Lz is
   taken about the central mass, and that the steering-tolerance checks run in `verify/` on
   the full simulation output.
4. IF a ghost file has no `z_mm` values THEN THE SYSTEM SHALL show ΔLz only and say that
   energy needs z.
4a. FOR the track file THE SYSTEM SHALL show ΔLz only, taken over its longest free-roll
   span, and SHALL NOT compute energy from its `z_mm`, with the on-page reason "z is
   computed from the fabric profile".
5. THE SYSTEM SHALL state in the panel that a small ΔE or ΔLz does not prove the model
   correct.

### Requirement 8: Validation score [MUST]
**User Story:** As a judge, I want one number for how well the ghost follows the real ball.

#### Acceptance Criteria
1. WHEN the real ball is loaded THE SYSTEM SHALL show the share of the focused ghost's rows
   at free-roll times (Requirement 14.5) that are green (d ≤ 2·u_D). A low score for an
   early ghost is an expected result, not an error. Rows
   at any other time SHALL NOT be counted, because the simulation models neither the
   collision nor the time before release.
2. WHEN the real ball is not loaded THE SYSTEM SHALL show "—" and "waiting for track file",
   and SHALL NOT show a score computed against another ghost.

### Requirement 9: Charts [MUST, except 9.3 SHOULD]
**User Story:** As a judge, I want to see the whole run at a glance, not only the current
frame.

#### Acceptance Criteria
1. THE SYSTEM SHALL plot distance from the central mass (mm) against `t_s` for every visible
   trajectory, with a reference line at the contact distance (23.574 mm).
2. THE SYSTEM SHALL plot drift (mm) between the focused ghost and the reference against
   `t_s`, and, when the reference is the real ball, the acceptable error (2·u_D) as a dashed
   curve over free-roll times.
3. [SHOULD] THE SYSTEM SHALL plot the estimated ΔE as a percentage of K0 against `t_s` for
   every visible ghost that has z, labelled as estimated.
4. THE SYSTEM SHALL name every line in a legend and draw a cursor at the current time.

### Requirement 10: Footage overlay [SHOULD]
**User Story:** As the experimenter, I want to put the overhead video under the ghosts, so
that the demo shows the real ball and the ghost in one picture.

#### Acceptance Criteria
1. THE SYSTEM SHALL load a local video file (mp4 or webm) by file picker or drag and drop,
   draw it under the trajectories, and show the video at time `t_s` of the timeline.
2. THE SYSTEM SHALL provide controls for frame width (cm), x and y shift (cm), rotation (°)
   and opacity, and an optional time offset that defaults to 0 s.
3. THE SYSTEM SHALL NOT upload the video, and SHALL release it when removed.
4. IF the browser cannot play the file THEN THE SYSTEM SHALL say so and suggest mp4/H.264
   or webm.

### Requirement 11: Presentation link [MUST]
**User Story:** As a judge reviewing remotely, I want to reach the project explanation from
the viewer.

#### Acceptance Criteria
1. THE SYSTEM SHALL link from the viewer header to `present.html`, defined by the
   `presentation-site` spec. This spec adds no other explanation page.
2. WHILE no track file is loaded THE SYSTEM SHALL say in the data badge that the viewer
   compares simulations with each other, not with reality.

### Requirement 12: Look and access [MUST]
**User Story:** As a judge, I want a polished, readable instrument on a laptop or a phone.

#### Acceptance Criteria
1. THE SYSTEM SHALL use a dark Halloween theme (cobweb decoration, moon, "Reanimate"
   wording) that does not change any number or label meaning.
2. THE SYSTEM SHALL lay out in one column on narrow screens and two columns from 980 px.
3. THE SYSTEM SHALL give every control a visible label or `aria-label`, and keep all
   controls usable by keyboard.
4. THE SYSTEM SHALL fall back to system fonts when web fonts cannot load.

### Requirement 13: Deployment and data integrity [MUST]
**User Story:** As the project owner, I want a stable public URL that keeps working if the
hardware, my computer or any tunnel is gone.

#### Acceptance Criteria
1. THE SYSTEM SHALL be static files in `web/`, with no build step, backend, login or runtime
   API.
2. THE SYSTEM SHALL be published at a stable public HTTPS URL on a static host. A tunnel to
   a local machine (e.g. ngrok) SHALL NOT count as deployment.
3. THE bundled files SHALL be byte-identical copies of their sources
   (`data/ground_truth/take1/E1_track.csv` and `runs/ghost/ghost_<tag>.csv`), listed in
   `web/data/manifest.json` with SHA-256, and a test SHALL check every listed copy against
   the manifest and, when the source is present, against the source.
4. THE repository SHALL store these CSV files without line-ending conversion, so the bytes
   served by the host equal the bytes in the manifest.
5. THE viewer thresholds and rig values SHALL be defined in one place.
6. THE SYSTEM SHALL never write to `data/ground_truth/`, `runs/` or `experiments/BOT-01`.

### Requirement 14: Real-ball flags [MUST]
**User Story:** As the experimenter, I want each row of the track file shown and used
according to the ball's state, so that the ghost is only judged where the simulation
applies.

#### Acceptance Criteria
1. THE SYSTEM SHALL read `flag` in the track file as:

   | flag | Meaning | Shown | Used for comparison |
   |---|---|---|---|
   | 1 | rolling freely on the fabric | yes | yes (the only comparison span; E1: frames 605–1531) |
   | 0 | ball not found | no, row skipped | no |
   | 2 | position jump | no, row skipped | no |
   | 3 | held before release | no | no |
   | 4 | stopped | yes, position held | no |
   | 5 | rolling on the rail | yes | no |
   | 6 | touched the central mass, horizontal distance ≤ 23.574 mm, until stop (E1: from frame 1532, 125 rows) | yes, labelled | no |

   Any other value, or an empty flag, SHALL be treated like 0.
2. THE SYSTEM SHALL NOT draw a marker or a path segment for rows with flag 0, 2 or 3, and
   SHALL NOT interpolate the real ball across them.
3. THE SYSTEM SHALL draw rows with flag 4, 5 or 6 in cyan but in a style distinct from
   flag 1 (hollow marker, dotted path), and SHALL name the style in the legend.
4. WHILE the real ball is at flag 6 THE SYSTEM SHALL label it "hit central mass" on the
   plan view and in the telemetry.
5. THE SYSTEM SHALL treat a time t as a free-roll time only when the real-ball row at t, or
   the two rows around t, have flag 1 and are at most 1.5 row spacings (1.5/120 s) apart.
6. THE SYSTEM SHALL use only free-roll times for the validation score, for drift against
   the real ball, for the acceptable-error glow and for sparks and flashes.
7. WHEN a track file is loaded THE SYSTEM SHALL report in the load message the number of
   rows per flag value and the frame range of the longest free-roll span.
