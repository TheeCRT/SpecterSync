# Design Document: Web Viewer

## Overview
A static page in `web/index.html` (the instrument), next to `web/present.html` from the
`presentation-site` spec. Plain ES modules, no framework, no build step, no dependencies.
Everything is computed in the browser from the loaded CSV files.

The design extends the modules already in `web/src/` rather than replacing them. Each
module has one job, and every module that does arithmetic is free of DOM access so it can
be tested with `node --test`.

Inputs are fixed to two layouts in the rig frame (origin at the ring centre, mm, 120 Hz):
the track file and the ghost file. The viewer converts mm to m and nothing else.

## Architecture

```
index.html ──► src/main.js  (state, UI wiring, render loop)
                 │
                 ├─ src/config.js    constants: rig geometry, viewer thresholds, limits, colours
                 ├─ src/csv.js       CSV → trajectory (two layouts, by column name)
                 ├─ src/analysis.js  sampling, polar, drift, acceptable error, sync score
                 ├─ src/estimate.js  energy and Lz estimates from positions
                 ├─ src/plot.js      plan view canvas
                 ├─ src/charts.js    time-series canvases
                 ├─ src/effects.js   ghost figure, spark, flash, synthesised sound
                 └─ src/footage.js   local video overlay (SHOULD)
data/manifest.json ──► bundled files with source path and SHA-256
tests/  ──► node --test, imports the DOM-free modules
```

Pure modules (no DOM, no globals): `config`, `csv`, `analysis`, `estimate`.
Canvas modules take a canvas and a plain state object: `plot`, `charts`, `effects`.
`footage` owns one `<video>` element. `main` is the only module that touches the page.
`web/package.json` holds only `{ "private": true, "type": "module" }` so Node loads the
modules as ES modules. It has no dependencies and no scripts that build anything.

## Components and Interfaces

### config.js
Single source for every number shown or used.
- Rig (from `product.md`): `R_WELL_M = 0.5`, `D_WELL_MM = 1000`, `R_CENTRAL_M = 0.018256`,
  `R_ORBIT_M = 0.003175`, `CONTACT_M = R_CENTRAL_M + R_ORBIT_M`.
- Physics: `G = 9.81`, `ROLL_FACTOR = 0.7` (translational + rotational KE of a rolling
  solid sphere, per unit mass, divided by v²).
- Time base: `ROW_DT_S = 1/120`, `ROW_DT_REL_TOL = 0.01`.
- Central mass: `CENTRAL_X_M = 0.0234`, `CENTRAL_Y_M = 0.0131` (data owner's decision, data
  pack of 4 Dec 2026). `CONTACT_FACTOR = 1.1`, `CONTACT_STOP_M = CONTACT_M · 1.1` (23.574 mm).
- Acceptable error: `UD_MULT = 2` (2·u_D_mm, real ball only, free-roll times only).
- Flags: `FREE_FLAG = 1`, `SHOWN_FLAGS = {1, 4, 5, 6}`, `FLAG_LABELS` (1 free roll,
  4 stopped, 5 on the rail, 6 hit central mass). Any other value is hidden.
- Limits: `MAX_FILE_BYTES = 20 * 1024 * 1024`.
- Colours: `TRUTH = #52E0CE`, `DRIFT = #FF8A3D`, `GHOST_COLORS` (purples, pink, yellow;
  never cyan or orange).
- `BUNDLED_GHOST_ORDER = ["v0", "L1", "L2", "L3"]`.

### csv.js
`parseTrajectoryCsv(text, name) → { kind, label, t, x, y, z, frame, flag, uD, hasZ, skipped, dtNote }`
1. Split lines, trim, drop blank lines and lines starting with `#`.
2. The first remaining line is the column row. Split on `,`, trim each name. Names are
   compared exactly (case-sensitive), so `t_s` never matches `t`.
3. Required: `frame`, `t_s`, `x_mm`, `y_mm`, `z_mm`. A missing one throws
   `"<name>: missing column <col>"`.
4. `kind = "track"` when both `flag` and `u_D_mm` are present, else `"ghost"`.
5. For each data row, read cells by the column index found in step 2, never by position.
   - `t_s`, `x_mm`, `y_mm` must be finite numbers; `t_s` must be greater than the last kept
     `t_s`. Otherwise the row is counted in `skipped` and not kept.
   - `z_mm`: empty cell → `NaN` (no value). A non-empty, non-numeric cell → `NaN` too.
   - `frame`, `flag`, `u_D_mm` are kept as numbers (`NaN` when empty).
6. Positions in m: `x = x_mm / 1000`, `y = y_mm / 1000`, `z = z_mm / 1000`. `t = t_s`.
   No other transform.
7. `hasZ` = every kept row has a finite `z`.
8. Fewer than 3 kept rows throws `"<name>: need at least 3 valid rows"`.
9. `dtNote`: median of `t[i+1] − t[i]`; if `|median − ROW_DT_S| / ROW_DT_S > ROW_DT_REL_TOL`
   the note says the spacing found.
10. `label`: for `ghost_<tag>.csv` the tag; otherwise the file name without `.csv`.

The size limit is checked in `main` before reading the file.

### analysis.js
- `sampleAt(traj, t)` linear interpolation; outside the time range returns the nearest row
  with `before: true` or `after: true`; returns `{ x, y, i, before, after }`.
- `inRange(traj, t)` = t within `[t₀, t_end]`.
- `velocityAt(traj, t)` central difference over ±1 row spacing, for the ghost figure
  direction only.
- `polar(p)` → `{ r, angleDeg ∈ [0, 360) }`.
- `drift(a, b, t)` = ‖a(t) − b(t)‖, or `null` when t is outside either range.
- `polar(p)` is taken about the central mass.
- `freeAt(real, t)`: true when the row at t, or both rows around t, have flag 1 and are at
  most 1.5 row spacings apart. Ghosts have no flags.
- `freeSpan(real)`: the longest run of consecutive flag-1 rows, returned as a view of the
  same arrays (no copy, no change).
- `acceptableError(real, t)` = `UD_MULT` · u_D interpolated at t, or `null` when t is not a
  free-roll time or the reference has no u_D.
- `syncScore(ghost, real)` = share of ghost rows at free-roll times whose drift ≤ acceptable
  error; `null` when there are none.
- `tRange(trajs)` = earliest start and latest end of the given trajectories.

### estimate.js
`estimatePhysics(traj) → { hasEnergy, k0, dENetPct, dEMaxRisePct, dLzPct, energySeries }`
- Velocities by central differences on interior rows i = 1 … n−2:
  `v = (p[i+1] − p[i−1]) / (t[i+1] − t[i−1])`.
- `Lz[i] = (x − xc)·vy − (y − yc)·vx` about the central mass.
  `dLzPct = 100·(Lz_last − Lz_first) / |Lz_first|`.
- A track file never gets energy (its z comes from the fabric profile); `main` passes its
  `freeSpan` so ΔLz covers free roll only.
- Only when `hasZ`: `E[i] = ROLL_FACTOR·(vx² + vy² + vz²) + G·z`,
  `k0 = ROLL_FACTOR·|v|²` at the first interior row, `dENetPct = 100·(E_last − E_first) / k0`,
  `dEMaxRisePct = 100·max over i<j of (E[j] − min E[..j]) / k0`,
  `energySeries = { t, dEPct }`.
- Without z: `hasEnergy = false`, energy fields `null`.
- No pass/fail field exists in the result, so the UI cannot show one.

### plot.js
`drawPlan(canvas, view)` where `view` holds: trajectories with colour and visibility,
focused id, reference id, t, zoom radius, toggles (grid, paths, sparks, ghost mode), ghost
offset multiple, footage draw callback. Draw order: well disc → footage → grid and angle
ticks → rim or dashed view edge → centre ball → paths → wake → drift line and spark → real
ball glow and marker → ghost markers → ghost figure → footnotes.
Screen mapping: `P(x, y) = [cx + x·s, cy − y·s]`, `s = 0.82·half / zoomRadius`.
Positions are drawn as read. The rim is centred on the origin; the central mass is drawn at
(`CENTRAL_X_M`, `CENTRAL_Y_M`). Real-ball rows with hidden flags are not drawn and break
the path; flags 4–6 use a hollow marker and dotted path.

### charts.js
`drawChart(canvas, { series, range, refs, tMin, tMax, cursorT })` with nice tick ranges,
negative ranges, dashed reference lines with labels, and clipping to the plot area. The time
axis runs from `tMin` to `tMax` in `t_s`. Legends are HTML lists built by `main`.

### effects.js
- `drawGhostFigure(ctx, x, y, angle, scale, alpha, bob)`: a ghost drawn with canvas paths
  (head arc, wavy hem, two eyes). No image file.
- `drawSpark(ctx, a, b, colour, strength, seed)`: jagged line, seeded so a paused frame is
  stable.
- `flash()`, `thunder()`, `zap()` (SHOULD): Web Audio oscillators and noise. No audio files.

### footage.js (SHOULD)
`load(file)`, `clear()`, `sync(t_s, playing, speed, offset)`, `draw(ctx, P, scale, opts)`.
Video time = `t_s + offset`, offset 0 by default. Uses `URL.createObjectURL` and revokes it
on clear.

### main.js
State: `{ ghosts[], real, focused, t, playing, speed, sound, toggles, zoom, magnify }`.
Boot: fetch `data/manifest.json` → fetch each listed file → parse → estimate → order ghosts
by `BUNDLED_GHOST_ORDER` → build list → render. If the manifest lists no files, show the
empty state and wait for uploads.
Loading: one file picker and drag and drop. Each CSV is size-checked, parsed, and routed by
`kind`: a track file replaces the real ball; a ghost file adds or replaces the ghost with the
same label. Video files go to `footage`.
Load message per file: rows kept, rows skipped, `dtNote`, or the error.
Render loop with `requestAnimationFrame`; `prefers-reduced-motion` disables flash, bobbing
and spark flicker.
Header links to `present.html`.

### Page
- `index.html`: header (data badge, link to present.html, Sound), hero, plan view card with
  controls and display options, right column (legend, telemetry, physics estimates and
  validation, ghosts and data with footage overlay), charts row, footer.
- `styles.css`: one stylesheet; dark Halloween theme with cobweb decoration and moon; mobile
  first, two columns from 980 px; font stacks end in system fonts.

### Deployment
- Cloudflare Pages, static files only: output directory `web`, no build command, no
  Functions, no environment variables.
- Two ways to publish, chosen by the owner:
  - Direct upload: `npx wrangler pages deploy web --project-name <name>` from a machine
    logged in to the owner's Cloudflare account. Needs no access to the GitHub repository
    and works from any branch.
  - Git integration: connect the repository in the Cloudflare dashboard. Needs the
    repository owner to authorise the Cloudflare GitHub app. Each branch gets a preview URL.
- The result is a stable HTTPS URL on `pages.dev` (or a custom domain).
- `web/package.json` is served as a static file. It holds nothing secret.

### Data and line endings
- `web/data/manifest.json`:
  `{ "files": [ { "file", "kind", "label", "source", "sha256", "bytes" } ] }`.
- Bundled copies are made with a byte copy, never by opening and re-saving.
- `.gitattributes` marks `web/data/*.csv`, `data/ground_truth/**/*.csv` and
  `runs/ghost/*.csv` as `-text`, so `core.autocrlf` cannot change their bytes.

## Data Models
Trajectory: `{ kind, label, file, t, x, y, z, frame, flag, uD, hasZ }`, arrays of numbers,
t in s, positions in m.
Ghost: `{ id, label, file, traj, colour, visible, est }`.
Real: `{ file, traj, visible }`.

## Correctness Properties

### Property 1: Columns are read by name
For any permutation of the column order, with or without the `flag` and `u_D_mm` columns
and any extra columns, parsing returns the same `t`, `x`, `y` and `z` values.

### Property 2: Only mm-to-m conversion
For any finite, strictly increasing `t_s` and finite `x_mm`, `y_mm`, the parsed values equal
`t_s` and `x_mm / 1000`, `y_mm / 1000` exactly (same floating-point result as the division).

### Property 3: Empty z is no value
For any file whose `z_mm` cells are all empty, every row with valid `t_s`, `x_mm`, `y_mm` is
kept, every `z` is `NaN`, and `hasZ` is false.

### Property 4: Skipped rows are counted
For any file, kept rows + skipped rows = data rows.

### Property 5: Layout detection
A column row containing `flag` and `u_D_mm` gives `kind = "track"`; any other valid column
row gives `kind = "ghost"`.

### Property 6: Interpolation bounds
`sampleAt` returns exact row values at row times and values between neighbours at any time
between them; outside the range it returns the nearest row with the matching flag.

### Property 7: Drift
Drift is symmetric, zero for identical trajectories, and `null` outside either time range.

### Property 8: Acceptable error
At a free-roll row the acceptable error equals 2·u_D of that row; at any time that is not a
free-roll time it is `null`.

### Property 11: Only free roll is scored
Changing real-ball positions in rows with flag ≠ 1 never changes the sync score.

### Property 9: Sync score
The score is 100% for a ghost identical to the real ball and 0% for one offset by more than
the acceptable error at every row.

### Property 10: Estimates on uniform circular motion
For uniform circular motion at constant z sampled at 1/120 s, `dLzPct` and `dENetPct` are
within 1e-6 % of zero, for any radius in 0.03–0.5 m and speed in 0.05–1 m/s.

## Error Handling
- Load errors name the file and the reason, and never stop other files from loading.
- A failed manifest or bundled fetch shows a message in the data panel; the page still works
  with uploaded files.
- Video errors keep the trajectories on screen.

## Testing Strategy
- `web/tests/*.test.js`, run with `node --test "web/tests/*.test.js"` (Node ≥ 21 for the glob, no packages).
- Example tests for each pure module run on small inline CSV strings in both layouts,
  including an E1-style file with empty `z_mm` and the columns in a different order.
- Property tests use a small seeded random generator in the test folder, 200 cases each,
  for properties 1–10.
- `data.test.js` reads `web/data/manifest.json`, checks the SHA-256 and size of every
  listed copy, and compares it byte for byte with its source when the source exists.
- Manual check in a browser: playback, upload of each layout, a file with a bad column,
  phone width, and the deployed URL.
